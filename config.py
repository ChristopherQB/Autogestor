import os

from dotenv import load_dotenv
from sqlalchemy import URL, make_url

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    url = make_url(DATABASE_URL)
    if url.drivername in {"postgres", "postgresql"}:
        DATABASE_URL = url.set(drivername="postgresql+psycopg")
elif os.getenv("POSTGRES_HOST"):
    DATABASE_URL = URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "autogestor"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.environ["POSTGRES_HOST"],
        database=os.getenv("POSTGRES_DB", "backend"),
    )
SECRET_KEY = os.getenv("SECRET_KEY")
IMAGE_STORAGE = os.getenv("IMAGE_STORAGE", "local").strip().lower()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "static/uploads/vehiculos")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if os.getenv("RENDER") else "false").lower() == "true"
COOKIE_SESION = "autogestor_session"
if IMAGE_STORAGE not in {"local", "cloudinary"}:
    raise RuntimeError("IMAGE_STORAGE debe ser local o cloudinary")
