"use strict";

const $ = id => document.getElementById(id);
const moneda = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN" });
const precio = valor => moneda.format(Number(valor) || 0);
const texto = valor => String(valor ?? "").replace(/[&<>"']/g, c => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
));
const titulo = v => [v.marca, v.modelo, v.año].join(" ");
const nombres = {
  dashboard: "Panel de control", vehiculos: "Inventario de vehículos",
  agregar: "Gestionar vehículo", buscar: "Buscar vehículos", usuarios: "Usuarios",
};
const vistas = {
  vehiculos: { ruta: "/vehiculos", lista: "inventoryGrid", mensaje: "inventoryMessage", limite: 12 },
  buscar: { ruta: "/vehiculos", lista: "searchResults", mensaje: "searchCount", limite: 12 },
  usuarios: { ruta: "/usuarios", lista: "usersList", mensaje: "usersMessage", limite: 20 },
};
let usuario;
let editando;
let seccion;
let sesion = 0;
let toastTimer;
let focoDetalle;
const paginas = {};
const solicitudes = {};
try { localStorage.removeItem("autogestor_token"); } catch {}

function toast(mensaje) {
  const el = $("toast");
  el.textContent = mensaje;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 4000);
}

function aplicarPermisos() {
  document.querySelectorAll("button.admin-only,.nav-item.admin-only,[data-admin='true']")
    .forEach(el => el.classList.toggle("hidden", usuario?.rol !== "admin"));
  $("sidebarUserName").textContent = usuario?.nombre ?? "";
  const roles = { admin: "Administrador", usuario: "Usuario", invitado: "Invitado · Solo lectura" };
  $("sidebarUserRole").textContent = roles[usuario?.rol] ?? "";
  document.querySelector('[data-section="dashboard"]').classList.toggle("hidden", usuario?.rol === "invitado");
}

function limpiarSesion(mensaje = "") {
  sesion++;
  usuario = editando = seccion = null;
  for (const vista of Object.keys(vistas)) paginas[vista] = 1;
  for (const id of [
    "detailContent", "inventoryGrid", "searchResults", "usersList", "existingImages",
    "vehiculosLista", "brandLegend", "searchCount", "usersMessage", "userFormMessage",
    "inventoryMessage", "vehicleFormMessage", "totalVehiculos", "valorInventario",
    "precioPromedio", "totalMarcas", "chartTotal", "dashboardMessage", "toast",
  ]) $(id).replaceChildren();
  for (const id of ["loginForm", "searchForm", "userForm", "vehicleForm"]) $(id).reset();
  for (const el of document.querySelectorAll(".pagination")) el.classList.add("hidden");
  $("detailModal").classList.add("hidden");
  $("toast").classList.add("hidden");
  $("appShell").classList.add("hidden");
  $("loginModal").classList.remove("hidden");
  $("loginError").textContent = mensaje;
  $("retryLogout").classList.add("hidden");
  document.querySelector(".chart-circle").style.background = "";
  aplicarPermisos();
}

class SolicitudObsoleta extends Error {}

function mostrarError(error) {
  if (!(error instanceof SolicitudObsoleta)) toast(error.message);
}

async function api(ruta, opciones = {}) {
  const actual = sesion;
  const headers = { "X-AutoGestor-Request": "1" };
  if (opciones.body && !(opciones.body instanceof FormData)) headers["Content-Type"] = "application/json";
  let respuesta;
  try {
    respuesta = await fetch(ruta, { ...opciones, headers });
  } catch {
    if (actual !== sesion) throw new SolicitudObsoleta();
    throw new Error("No se pudo conectar con el servidor. Intenta nuevamente.");
  }
  const json = respuesta.headers.get("Content-Type")?.includes("application/json");
  const datos = json ? await respuesta.json() : null;
  if (actual !== sesion) throw new SolicitudObsoleta();
  if (respuesta.status === 401 && ruta !== "/sesion") {
    limpiarSesion(usuario ? "Tu sesión expiró. Inicia sesión nuevamente." : "");
    throw new SolicitudObsoleta();
  }
  if (!respuesta.ok) {
    const detalle = datos?.detail;
    const mensaje = Array.isArray(detalle) ? detalle.map(e => e.msg).join(". ") : detalle;
    throw new Error(typeof mensaje === "string" ? mensaje : "No se pudo completar la solicitud.");
  }
  return { datos, total: Number(respuesta.headers.get("X-Total-Count") ?? 0) };
}

function imagenSegura(valor) {
  if (!valor) return "";
  try {
    const url = new URL(valor, location.origin);
    if (url.origin === location.origin && url.pathname.startsWith("/static/uploads/vehiculos/")) {
      return url.pathname;
    }
    if (url.protocol === "https:" && url.hostname === "res.cloudinary.com") return url.href;
  } catch {}
  return "";
}

function etiquetaFoto(url, alt, clase = "") {
  const ruta = imagenSegura(url);
  return ruta
    ? '<img class="' + clase + '" loading="lazy" decoding="async" src="' + texto(ruta) + '" alt="' + texto(alt) + '">'
    : '<div class="vehicle-photo-empty">Sin fotografía</div>';
}

function renderVehiculos(contenedor, lista) {
  contenedor.replaceChildren();
  for (const v of lista) {
    const card = document.createElement("article");
    card.className = "vehicle-card";
    const img = v.imagenes.find(i => i.principal) || v.imagenes[0];
    card.innerHTML = etiquetaFoto(img?.url, "Foto de " + titulo(v), "vehicle-photo")
      + '<div class="vehicle-info"><span class="state-pill ' + texto(v.estado) + '">' + texto(v.estado)
      + '</span><h3>' + texto(titulo(v)) + '</h3><p>' + v.kilometraje.toLocaleString("es-MX") + ' km · '
      + texto(v.color) + '</p><strong>' + precio(v.precio) + '</strong><div class="vehicle-actions">'
      + '<button type="button" data-action="ver">Ver detalles</button>'
      + (usuario?.rol === "admin"
        ? '<button type="button" data-action="editar">Editar</button>'
          + '<button type="button" data-action="publicar">' + (v.publicado ? "Quitar del catálogo" : "Publicar en catálogo") + '</button>'
          + '<button type="button" class="danger" data-action="eliminar">Eliminar</button>'
        : '') + '</div></div>';
    card.querySelector('[data-action="ver"]').onclick = event => verDetalle(v.id, event.currentTarget);
    card.querySelector('[data-action="editar"]')?.addEventListener("click", () => abrirFormulario(v.id));
    card.querySelector('[data-action="publicar"]')?.addEventListener("click", async event => {
      if (!v.publicado && !confirm("¿Compartir esta ficha y sus fotos con los invitados?")) return;
      const boton = event.currentTarget;
      boton.disabled = true;
      try {
        await api("/vehiculos/" + v.id + "/publicacion", {
          method: "PUT", body: JSON.stringify({ publicado: !v.publicado }),
        });
        if (vistas[seccion]) await cargarPagina(seccion);
      } catch (error) {
        mostrarError(error);
      } finally {
        boton.disabled = false;
      }
    });
    card.querySelector('[data-action="eliminar"]')?.addEventListener("click", event => eliminarVehiculo(v.id, event.currentTarget));
    contenedor.append(card);
  }
}

function renderUsuarios(contenedor, lista) {
  contenedor.replaceChildren();
  for (const u of lista) {
    const fila = document.createElement("div");
    fila.className = "user-row" + (u.activo ? "" : " inactive");
    const propia = u.id === usuario?.id;
    fila.innerHTML = '<div><strong>' + texto(u.nombre) + (propia ? ' (Tú)' : '') + '</strong><p>'
      + texto(u.email) + '</p><p>' + (u.activo ? "Cuenta activa" : "Cuenta desactivada")
      + '</p></div><div class="user-row-controls"><select aria-label="Rol de ' + texto(u.nombre)
      + '"><option value="usuario">Usuario</option><option value="invitado">Invitado</option><option value="admin">Administrador</option></select>'
      + '<button type="button">' + (u.activo ? "Desactivar" : "Activar") + '</button></div>';
    const selector = fila.querySelector("select");
    const boton = fila.querySelector("button");
    selector.value = u.rol;
    selector.disabled = boton.disabled = propia;
    async function guardar(cambios) {
      selector.disabled = boton.disabled = true;
      try {
        await api("/usuarios/" + u.id, { method: "PATCH", body: JSON.stringify(cambios) });
        toast("Usuario actualizado.");
        await cargarPagina("usuarios");
      } catch (error) {
        selector.value = u.rol;
        mostrarError(error);
      } finally {
        selector.disabled = boton.disabled = propia;
      }
    }
    selector.onchange = () => {
      if (confirm("¿Cambiar el rol de " + u.nombre + "?")) guardar({ rol: selector.value });
      else selector.value = u.rol;
    };
    boton.onclick = () => {
      if (confirm((u.activo ? "¿Desactivar " : "¿Activar ") + u.nombre + "?")) guardar({ activo: !u.activo });
    };
    contenedor.append(fila);
  }
}

async function cargarPagina(vista, pagina = paginas[vista] ?? 1) {
  const config = vistas[vista];
  const indice = solicitudes[vista] = (solicitudes[vista] ?? 0) + 1;
  const filtros = new URLSearchParams({ pagina, limite: config.limite });
  if (vista === "buscar") {
    for (const [campo, valor] of new FormData($("searchForm"))) {
      if (valor.trim()) filtros.set(campo, valor.trim());
    }
  }
  const lista = $(config.lista);
  const mensaje = $(config.mensaje);
  const controles = $("pagination-" + vista);
  mensaje.textContent = "Cargando…";
  lista.setAttribute("aria-busy", "true");
  controles.classList.add("hidden");
  try {
    const { datos, total } = await api(config.ruta + "?" + filtros);
    if (indice !== solicitudes[vista]) return;
    const ultima = Math.max(1, Math.ceil(total / config.limite));
    if (pagina > ultima) return cargarPagina(vista, ultima);
    paginas[vista] = pagina;
    mensaje.textContent = total === 0 ? "Sin resultados." : total + (vista === "usuarios" ? " cuenta(s)" : " vehículo(s)");
    (vista === "usuarios" ? renderUsuarios : renderVehiculos)(lista, datos);
    controles.classList.toggle("hidden", ultima <= 1);
    controles.querySelector("span").textContent = "Página " + pagina + " de " + ultima;
    const [anterior, siguiente] = controles.querySelectorAll("button");
    anterior.disabled = pagina === 1;
    siguiente.disabled = pagina === ultima;
    anterior.onclick = () => cargarPagina(vista, pagina - 1);
    siguiente.onclick = () => cargarPagina(vista, pagina + 1);
  } catch (error) {
    if (indice === solicitudes[vista] && !(error instanceof SolicitudObsoleta)) {
      lista.replaceChildren();
      mensaje.textContent = error.message;
    }
  } finally {
    if (indice === solicitudes[vista]) lista.removeAttribute("aria-busy");
  }
}

async function cargarDashboard() {
  const mensaje = $("dashboardMessage");
  const estado = $("serverStatusText");
  mensaje.textContent = "Cargando estadísticas…";
  try {
    const { datos } = await api("/vehiculos/estadisticas");
    mensaje.textContent = "";
    estado.textContent = "Sistema conectado";
    estado.parentElement.dataset.ready = "true";
    $("totalVehiculos").textContent = datos.total;
    $("valorInventario").textContent = precio(datos.valor);
    $("precioPromedio").textContent = precio(datos.precio_promedio);
    $("totalMarcas").textContent = datos.marcas.length;
    $("chartTotal").textContent = datos.total;
    $("brandLegend").textContent = datos.marcas.map(m => m.marca + ": " + m.cantidad).join(" · ") || "Sin información";
    const colores = ["#1677ff", "#39a0ff", "#1551a7", "#285b83", "#172233"];
    let angulo = 0;
    const partes = datos.marcas.map((marca, i) => {
      const inicio = angulo;
      angulo += marca.cantidad / datos.total * 360;
      return colores[i % colores.length] + " " + inicio + "deg " + angulo + "deg";
    });
    document.querySelector(".chart-circle").style.background =
      partes.length ? "conic-gradient(" + partes.join(",") + ")" : "#172233";
    $("vehiculosLista").replaceChildren();
    for (const v of datos.recientes) {
      const boton = document.createElement("button");
      boton.type = "button";
      boton.className = "vehicle-row";
      boton.innerHTML = '<span class="vehicle-brand">' + texto(v.marca) + '</span><span class="vehicle-muted">'
        + texto(v.modelo) + '</span><span class="vehicle-muted">' + v.año + '</span><span class="vehicle-price">'
        + precio(v.precio) + '</span>';
      boton.onclick = () => verDetalle(v.id, boton);
      $("vehiculosLista").append(boton);
    }
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) {
      mensaje.textContent = error.message;
      estado.textContent = "Conexión sin verificar";
      estado.parentElement.dataset.ready = "false";
    }
  }
}

function irA(destino) {
  if (!usuario || (["agregar", "usuarios"].includes(destino) && usuario.rol !== "admin")) return;
  if (usuario.rol === "invitado" && !["vehiculos", "buscar"].includes(destino)) return;
  seccion = destino;
  document.querySelectorAll(".page-section").forEach(el => el.classList.toggle("hidden", el.id !== "section-" + destino));
  document.querySelectorAll(".nav-item[data-section]").forEach(el => {
    el.classList.toggle("active", el.dataset.section === destino);
    if (el.dataset.section === destino) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
  document.querySelector(".topbar h1").textContent =
    usuario.rol === "invitado" && destino === "vehiculos" ? "Catálogo de vehículos" : nombres[destino];
  if (destino === "dashboard") cargarDashboard();
  if (vistas[destino]) cargarPagina(destino);
  window.scrollTo({ top: 0 });
}

async function iniciar() {
  try {
    usuario = (await api("/usuarios/me")).datos;
    aplicarPermisos();
    $("loginModal").classList.add("hidden");
    $("appShell").classList.remove("hidden");
    irA(usuario.rol === "invitado" ? "vehiculos" : "dashboard");
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) $("loginError").textContent = error.message;
  }
}

async function abrirFormulario(id = null) {
  if (usuario?.rol !== "admin") return;
  const form = $("vehicleForm");
  const boton = $("saveVehicleButton");
  const mensaje = $("vehicleFormMessage");
  editando = null;
  form.reset();
  boton.disabled = Boolean(id);
  mensaje.textContent = id ? "Cargando vehículo…" : "";
  $("existingImages").replaceChildren();
  $("vehicleFormTitle").textContent = id ? "Editar vehículo" : "Agregar vehículo";
  irA("agregar");
  const actual = solicitudes.formulario = (solicitudes.formulario ?? 0) + 1;
  if (!id) return;
  try {
    const { datos } = await api("/vehiculos/" + id);
    if (actual !== solicitudes.formulario) return;
    editando = datos;
    for (const [campo, valor] of Object.entries(datos)) {
      const input = form.elements.namedItem(campo);
      if (input) input.value = valor ?? "";
    }
    mostrarFotos();
    mensaje.textContent = "";
    boton.disabled = false;
  } catch (error) {
    if (actual === solicitudes.formulario && !(error instanceof SolicitudObsoleta)) mensaje.textContent = error.message;
  }
}

function mostrarFotos() {
  const cont = $("existingImages");
  cont.replaceChildren();
  for (const img of editando.imagenes) {
    const tile = document.createElement("div");
    tile.className = "photo-tile";
    tile.innerHTML = etiquetaFoto(img.url, "Foto del vehículo")
      + '<div class="photo-actions"><button type="button" data-action="portada">Hacer portada</button>'
      + '<button type="button" data-action="borrar">Eliminar</button></div>';
    const portada = tile.querySelector('[data-action="portada"]');
    portada.disabled = img.principal;
    if (img.principal) portada.textContent = "Portada";
    const borrar = tile.querySelector('[data-action="borrar"]');
    const base = "/vehiculos/" + editando.id + "/imagenes/" + img.id;
    async function modificar(ruta, metodo) {
      portada.disabled = borrar.disabled = true;
      const id = editando.id;
      try {
        await api(ruta, { method: metodo });
        const { datos } = await api("/vehiculos/" + id);
        if (editando?.id === id) { editando = datos; mostrarFotos(); }
      } catch (error) {
        mostrarError(error);
      } finally {
        portada.disabled = img.principal;
        borrar.disabled = false;
      }
    }
    portada.onclick = () => modificar(base + "/principal", "PUT");
    borrar.onclick = () => { if (confirm("¿Eliminar esta fotografía?")) modificar(base, "DELETE"); };
    cont.append(tile);
  }
}

async function guardarVehiculo(event) {
  event.preventDefault();
  const boton = $("saveVehicleButton");
  if (boton.disabled || usuario?.rol !== "admin") return;
  const mensaje = $("vehicleFormMessage");
  const datos = Object.fromEntries(new FormData(event.currentTarget));
  datos.año = Number(datos.año);
  datos.kilometraje = Number(datos.kilometraje);
  datos.descripcion ||= null;
  const fotos = Array.from($("vehicleImages").files);
  if (fotos.some(foto => foto.size > 5 * 1024 * 1024) || fotos.length + (editando?.imagenes.length ?? 0) > 10) {
    mensaje.textContent = "Adjunta hasta 10 fotografías por vehículo, de máximo 5 MB cada una.";
    return;
  }
  boton.disabled = true;
  mensaje.textContent = "Guardando…";
  try {
    const id = editando?.id;
    const { datos: guardado } = await api(id ? "/vehiculos/" + id : "/vehiculos", {
      method: id ? "PUT" : "POST", body: JSON.stringify(datos),
    });
    let fallidas = 0;
    for (const foto of fotos) {
      const body = new FormData();
      body.append("archivo", foto);
      try { await api("/vehiculos/" + guardado.id + "/imagenes", { method: "POST", body }); }
      catch (error) {
        if (error instanceof SolicitudObsoleta) throw error;
        fallidas++;
      }
    }
    editando = null;
    toast(fallidas ? "Vehículo guardado. " + fallidas + " foto(s) pendientes de subir." : "Vehículo guardado.");
    if (seccion === "agregar") irA("vehiculos");
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) mensaje.textContent = error.message;
  } finally {
    boton.disabled = false;
  }
}

async function eliminarVehiculo(id, boton) {
  if (!confirm("¿Eliminar el vehículo y sus fotografías?")) return;
  boton.disabled = true;
  try {
    await api("/vehiculos/" + id, { method: "DELETE" });
    toast("Vehículo eliminado.");
    if (vistas[seccion]) await cargarPagina(seccion);
  } catch (error) {
    mostrarError(error);
  } finally {
    boton.disabled = false;
  }
}

async function verDetalle(id, origen) {
  try {
    const { datos: v } = await api("/vehiculos/" + id);
    $("detailContent").innerHTML = '<h2>' + texto(titulo(v)) + '</h2><span class="state-pill ' + texto(v.estado)
      + '">' + texto(v.estado) + '</span><div class="detail-gallery">'
      + (v.imagenes.length ? v.imagenes.map(img => etiquetaFoto(img.url, "Foto de " + titulo(v))).join("")
        : '<div class="vehicle-photo-empty">Sin fotografías</div>')
      + '</div><p><strong>' + precio(v.precio) + '</strong></p><p>Kilometraje: '
      + v.kilometraje.toLocaleString("es-MX") + ' km</p><p>Color: ' + texto(v.color)
      + '</p><p>' + texto(v.descripcion || "Sin descripción adicional.") + '</p>';
    focoDetalle = origen;
    $("detailModal").classList.remove("hidden");
    $("closeDetail").focus();
  } catch (error) {
    mostrarError(error);
  }
}

function cerrarDetalle() {
  $("detailModal").classList.add("hidden");
  focoDetalle?.focus();
}

$("userForm").addEventListener("submit", async event => {
  event.preventDefault();
  const boton = $("saveUserButton");
  if (boton.disabled || usuario?.rol !== "admin") return;
  const form = event.currentTarget;
  const mensaje = $("userFormMessage");
  boton.disabled = true;
  mensaje.textContent = "Creando usuario…";
  try {
    const body = JSON.stringify(Object.fromEntries(new FormData(form)));
    await api("/usuarios", { method: "POST", body });
    form.reset();
    mensaje.textContent = "Usuario registrado.";
    await cargarPagina("usuarios");
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) mensaje.textContent = error.message;
  } finally {
    boton.disabled = false;
  }
});

$("loginForm").addEventListener("submit", async event => {
  event.preventDefault();
  const boton = event.currentTarget.querySelector('[type="submit"]');
  if (boton.disabled) return;
  boton.disabled = true;
  $("loginError").textContent = "";
  try {
    const credenciales = { email: $("loginEmail").value, contraseña: $("loginPassword").value };
    $("loginPassword").value = "";
    await api("/sesion", { method: "POST", body: JSON.stringify(credenciales) });
    try { sessionStorage.removeItem("autogestor_cierre_pendiente"); } catch {}
    await iniciar();
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) $("loginError").textContent = error.message;
  } finally {
    boton.disabled = false;
  }
});

async function cerrarSesion() {
  limpiarSesion();
  const boton = $("loginForm").querySelector('[type="submit"]');
  boton.disabled = true;
  try {
    await api("/logout", { method: "POST" });
  } catch (error) {
    if (!(error instanceof SolicitudObsoleta)) {
      try { sessionStorage.setItem("autogestor_cierre_pendiente", "1"); } catch {}
      $("loginError").textContent = "Se limpió la pantalla. El servidor no confirmó el cierre. Vuelve a intentar.";
      $("retryLogout").classList.remove("hidden");
      return;
    }
  } finally {
    boton.disabled = false;
  }
  try { sessionStorage.removeItem("autogestor_cierre_pendiente"); } catch {}
}
$("logoutButton").onclick = cerrarSesion;
$("retryLogout").onclick = cerrarSesion;

for (const enlace of document.querySelectorAll(".nav-item[data-section]")) {
  const destino = enlace.dataset.section;
  enlace.setAttribute("aria-label", nombres[destino]);
  enlace.addEventListener("click", event => {
    event.preventDefault();
    if (destino === "agregar") abrirFormulario();
    else irA(destino);
  });
}
for (const id of ["verVehiculosButton", "verTodosButton", "cancelVehicleForm"]) $(id).onclick = () => irA("vehiculos");
for (const id of ["agregarVehiculoButton", "nuevoDesdeInventario"]) $(id).onclick = () => abrirFormulario();
$("vehicleForm").addEventListener("submit", guardarVehiculo);
$("searchForm").addEventListener("submit", event => { event.preventDefault(); cargarPagina("buscar", 1); });
$("clearSearch").onclick = () => { $("searchForm").reset(); cargarPagina("buscar", 1); };
$("closeDetail").onclick = cerrarDetalle;
$("detailModal").onclick = event => { if (event.target === $("detailModal")) cerrarDetalle(); };
$("detailModal").addEventListener("keydown", event => {
  if (event.key === "Escape") cerrarDetalle();
  if (event.key === "Tab") { event.preventDefault(); $("closeDetail").focus(); }
});

limpiarSesion();
let cierrePendiente = false;
try { cierrePendiente = sessionStorage.getItem("autogestor_cierre_pendiente") === "1"; } catch {}
if (!cierrePendiente) iniciar();
else {
  $("loginError").textContent = "Queda pendiente confirmar el cierre con el servidor.";
  $("retryLogout").classList.remove("hidden");
}
