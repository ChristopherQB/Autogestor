import io
import os
from pathlib import Path
from urllib.parse import unquote, urlparse
from uuid import uuid4

import cloudinary
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError
from fastapi import HTTPException, UploadFile
from PIL import Image

from config import IMAGE_STORAGE, UPLOAD_DIR

MAX_BYTES = 5 * 1024 * 1024
MAX_LADO = 6000
MAX_PIXELES = 16_000_000
FORMATOS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
PREFIJO_LOCAL = "/static/uploads/vehiculos/"
PREFIJO_NUBE = "autogestor/vehiculos/"


class ErrorAlmacenamiento(Exception):
    """El almacenamiento no pudo completar la operación."""


def leer_imagen(archivo: UploadFile) -> tuple[bytes, str]:
    try:
        contenido = archivo.file.read(MAX_BYTES + 1)
    finally:
        archivo.file.close()
    if len(contenido) > MAX_BYTES:
        raise HTTPException(413, "La imagen supera los 5 MB")
    try:
        with Image.open(io.BytesIO(contenido), formats=list(FORMATOS)) as imagen:
            ancho, alto = imagen.size
            if max(ancho, alto) > MAX_LADO or ancho * alto > MAX_PIXELES:
                raise HTTPException(422, "La imagen excede las dimensiones permitidas")
            if getattr(imagen, "n_frames", 1) != 1:
                raise HTTPException(422, "Envía una imagen sin animación")
            extension = FORMATOS[imagen.format]
            imagen.verify()
        with Image.open(io.BytesIO(contenido), formats=list(FORMATOS)) as imagen:
            imagen.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "Envía una imagen JPG, PNG o WebP válida") from None
    return contenido, extension


def destino_imagen(extension: str) -> tuple[str, str | None]:
    nombre = uuid4().hex
    if IMAGE_STORAGE == "cloudinary":
        return "", f"{PREFIJO_NUBE}{nombre}"
    return f"{PREFIJO_LOCAL}{nombre}{extension}", None


def configurar_cloudinary() -> None:
    credenciales = {
        campo: os.getenv(f"CLOUDINARY_{campo.upper()}")
        for campo in (
            "cloud_name",
            "api_key",
            "api_secret",
        )
    }
    if not all(credenciales.values()):
        raise ErrorAlmacenamiento("Cloudinary no está configurado")
    cloudinary.config(**credenciales, secure=True)


def guardar_imagen(contenido: bytes, url: str, public_id: str | None) -> str:
    try:
        if public_id:
            configurar_cloudinary()
            resultado = cloudinary.uploader.upload(
                contenido,
                public_id=public_id,
                resource_type="image",
                overwrite=False,
                timeout=20,
            )
            url = resultado.get("secure_url")
            if resultado.get("public_id") != public_id or not url or len(url) > 500:
                raise ErrorAlmacenamiento("Respuesta de Cloudinary inválida")
            return url
        with (Path(UPLOAD_DIR) / Path(url).name).open("xb") as archivo:
            archivo.write(contenido)
        return url
    except (CloudinaryError, OSError):
        raise ErrorAlmacenamiento("No se pudo guardar la imagen") from None


def id_cloudinary_legacy(url: str) -> str | None:
    datos = urlparse(url)
    partes = unquote(datos.path).strip("/").split("/")
    if (
        datos.scheme != "https"
        or datos.hostname != "res.cloudinary.com"
        or partes[:3] != [os.getenv("CLOUDINARY_CLOUD_NAME"), "image", "upload"]
    ):
        return None
    resto = partes[3:]
    if resto and resto[0].startswith("v") and resto[0][1:].isdigit():
        resto = resto[1:]
    candidato = "/".join(resto).rsplit(".", 1)[0]
    return candidato if candidato.startswith(PREFIJO_NUBE) else None


def borrar_imagen(url: str, public_id: str | None) -> None:
    try:
        if url.startswith(PREFIJO_LOCAL):
            (Path(UPLOAD_DIR) / Path(url).name).unlink(missing_ok=True)
            return
        public_id = public_id or id_cloudinary_legacy(url)
        if not public_id or not public_id.startswith(PREFIJO_NUBE):
            raise ErrorAlmacenamiento("Identificador de imagen desconocido")
        configurar_cloudinary()
        resultado = cloudinary.uploader.destroy(
            public_id,
            resource_type="image",
            invalidate=True,
            timeout=20,
        )
        if resultado.get("result") not in {"ok", "not found"}:
            raise ErrorAlmacenamiento("El proveedor rechazó el borrado")
    except (CloudinaryError, OSError):
        raise ErrorAlmacenamiento("No se pudo borrar la imagen") from None
