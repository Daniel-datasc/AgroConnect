const BASE = (window.AGRO_API || "").replace(/\/$/, "");
const CLAVE = "agro.sesion";

export class ErrorApi extends Error {
  constructor(estado, mensaje) {
    super(mensaje);
    this.estado = estado;
  }
}

let sesion = leer();

function leer() {
  try {
    return JSON.parse(sessionStorage.getItem(CLAVE));
  } catch {
    return null;
  }
}

function escribir(datos) {
  if (!datos) return sessionStorage.removeItem(CLAVE);
  sessionStorage.setItem(CLAVE, JSON.stringify(datos));
}

function guardar(datos) {
  sesion = datos;
  try {
    escribir(datos);
  } catch {
    /* almacenamiento no disponible: la sesión vive solo en memoria */
  }
}

export const sesionActual = () => sesion;
export const cerrarSesion = () => guardar(null);

function mensaje(datos, estado) {
  if (estado === 429) return "Demasiadas solicitudes. Espera un minuto e inténtalo de nuevo.";
  if (!datos) return `Error ${estado}`;
  if (typeof datos.detail === "string") return datos.detail;
  return Object.entries(datos)
    .map(([campo, msgs]) => `${campo}: ${[].concat(msgs).join(" ")}`)
    .join(" · ");
}

function opciones(metodo, cuerpo, token) {
  const headers = {};
  if (cuerpo) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  return { method: metodo, headers, body: cuerpo ? JSON.stringify(cuerpo) : undefined };
}

async function enviar(ruta, config) {
  try {
    return await fetch(BASE + ruta, config);
  } catch {
    throw new ErrorApi(0, "No se pudo conectar con la API. Si estaba inactiva, espera un minuto e inténtalo otra vez.");
  }
}

const leerCuerpo = (res) => (res.status === 204 ? null : res.json().catch(() => null));

export async function iniciarSesion(correo, clave) {
  const res = await enviar("/api/auth/token/", opciones("POST", { username: correo, password: clave }));
  const datos = await leerCuerpo(res);
  if (res.status === 401) throw new ErrorApi(401, "Correo o contraseña incorrectos.");
  if (!res.ok) throw new ErrorApi(res.status, mensaje(datos, res.status));
  guardar(datos);
}

async function renovar() {
  if (!sesion?.refresh) return false;
  const res = await enviar("/api/auth/token/refresh/", opciones("POST", { refresh: sesion.refresh }));
  if (!res.ok) return false;
  guardar({ ...sesion, ...(await res.json()) });
  return true;
}

export async function api(ruta, { metodo = "GET", cuerpo } = {}, reintento = true) {
  const res = await enviar(ruta, opciones(metodo, cuerpo, sesion?.access));
  if (res.status === 401 && reintento && (await renovar())) return api(ruta, { metodo, cuerpo }, false);
  if (res.status === 401) {
    guardar(null);
    throw new ErrorApi(401, "Tu sesión expiró. Inicia sesión de nuevo.");
  }
  const datos = await leerCuerpo(res);
  if (!res.ok) throw new ErrorApi(res.status, mensaje(datos, res.status));
  return datos;
}

export async function pagina(ruta, n = 1) {
  const separador = ruta.includes("?") ? "&" : "?";
  const datos = await api(`${ruta}${separador}page=${n}`);
  return { filas: datos.results, total: datos.count, anterior: Boolean(datos.previous), siguiente: Boolean(datos.next) };
}

export async function todos(ruta) {
  const filas = [];
  for (let n = 1; ; n++) {
    const p = await pagina(ruta, n);
    filas.push(...p.filas);
    if (!p.siguiente) return filas;
  }
}
