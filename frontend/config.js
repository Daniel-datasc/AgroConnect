// URL base de la API.
// En local no cambies nada: se usa http://localhost:8000.
// Al desplegar, reemplaza la dirección de ejemplo por la URL real de tu API en Render.
const API_REMOTA = "https://agroconnect-api-9tuf.onrender.com";

const esLocal = ["localhost", "127.0.0.1"].includes(location.hostname);
window.AGRO_API = esLocal ? "http://localhost:8000" : API_REMOTA;
