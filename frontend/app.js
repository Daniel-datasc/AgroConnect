import { api, pagina, todos, iniciarSesion, cerrarSesion, sesionActual } from "./api.js";

const formato = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 2 });
const num = (v) => (v === null || v === undefined ? "—" : formato.format(Number(v)));
const hoy = () => new Date().toLocaleDateString("sv-SE");
const esAdmin = () => sesionActual()?.rol === "administrador";
let mensajeFlash = "";
let estado = { ruta: "", pagina: 1, edicion: null };

/* ---------- DOM: los datos siempre se insertan como texto (nunca innerHTML) ---------- */
function asignar(nodo, clave, valor) {
  if (clave.includes("-") || clave === "role") return nodo.setAttribute(clave, valor);
  nodo[clave] = valor;
}

function el(tag, props = {}, ...hijos) {
  const nodo = document.createElement(tag);
  Object.entries(props).forEach(([clave, valor]) => asignar(nodo, clave, valor));
  nodo.append(...hijos.filter(Boolean));
  return nodo;
}

function campo({ et, tipo = "text", opciones, soloAdmin, soloCrear, ancho, inicial, ...attrs }) {
  const input =
    tipo === "select"
      ? el("select", { required: true, ...attrs }, ...opciones.map(([v, t]) => el("option", { value: v, textContent: t })))
      : el("input", { type: tipo, required: true, ...attrs });
  if (inicial !== undefined) input.value = inicial;
  return el("label", { className: ancho ? "campo ancho" : "campo" }, el("span", { textContent: et }), input);
}

const avisar = (nodo, texto, clase) => Object.assign(nodo, { textContent: texto, className: `aviso ${clase}` });

function formulario({ titulo, campos, enviar, etiqueta = "Guardar", cancelar }) {
  const aviso = el("p", { role: "status", className: "aviso" });
  const boton = el("button", { className: "btn", type: "submit", textContent: etiqueta });
  const cancelarBoton = cancelar ? el("button", { className: "btn sec", type: "button", textContent: "Cancelar", onclick: cancelar }) : null;
  const form = el("form", { className: "form" }, ...campos.map(campo), boton, cancelarBoton);
  form.onsubmit = async (evento) => {
    evento.preventDefault();
    boton.disabled = true;
    try {
      mensajeFlash = await enviar(Object.fromEntries(new FormData(form)));
      return render();
    } catch (error) {
      avisar(aviso, error.message, "error");
    }
    boton.disabled = false;
  };
  return el("section", { className: "tarjeta" }, el("h2", { textContent: titulo }), form, aviso);
}

/* ---------- Tema claro / oscuro ---------- */
function cambiarTema(tema) {
  document.documentElement.dataset.theme = tema;
  try {
    localStorage.setItem("agro.tema", tema);
  } catch {
    /* sin almacenamiento: el cambio dura mientras la pestaña esté abierta */
  }
}

function interruptorTema() {
  const oscuro = () => document.documentElement.dataset.theme === "dark";
  const boton = el("button", { className: "tema", type: "button", role: "switch", "aria-label": "Modo oscuro" }, el("span", { className: "perilla" }));
  const sincronizar = () => boton.setAttribute("aria-checked", String(oscuro()));
  boton.onclick = () => {
    cambiarTema(oscuro() ? "light" : "dark");
    sincronizar();
  };
  sincronizar();
  return boton;
}

/* ---------- Resumen ---------- */
async function vistaResumen() {
  const { totales: t, por_cultivo: cultivos } = await api("/api/reportes/resumen/");
  const indicadores = [
    ["Cultivos activos", num(t.cultivos_activos)],
    ["Agua usada (m³)", num(t.total_agua)],
    ["Huella promedio (kg CO₂e)", num(t.huella_promedio)],
    ["Stock total", num(t.stock_total)],
  ];
  const maximo = Math.max(...cultivos.map((c) => Number(c.huella_promedio)), 1);
  const barra = (c) => {
    const relleno = el("span");
    relleno.style.width = `${(Number(c.huella_promedio) / maximo) * 100}%`;
    return el("div", { className: "fila-barra" }, el("span", { textContent: c.nombre }), el("div", { className: "barra" }, relleno), el("b", { textContent: num(c.huella_promedio) }));
  };
  return el(
    "section",
    {},
    el("h1", { textContent: "Resumen de sostenibilidad" }),
    el("div", { className: "kpis" }, ...indicadores.map(([et, valor]) => el("div", { className: "tarjeta kpi" }, el("span", { className: "sub", textContent: et }), el("strong", { textContent: valor })))),
    el("div", { className: "tarjeta" }, el("h2", { textContent: "Huella de carbono por cultivo" }), ...(cultivos.length ? cultivos.map(barra) : [el("p", { className: "sub", textContent: "Aún no hay reportes." })])),
  );
}

/* ---------- Pantallas de listado, alta y edición ---------- */
const TIPOS = [["vid", "Vid"], ["maiz", "Maíz"], ["trigo", "Trigo"], ["palto", "Palto"], ["cerezo", "Cerezo"], ["otro", "Otro"]];
const TIPO_ETIQUETA = Object.fromEntries(TIPOS);
const UNIDADES = [["kg", "kg"], ["lts", "lts"], ["un", "un"]];
const MOVIMIENTO_ETIQUETA = { entrada: "Entrada", salida: "Salida" };
const decimal = { tipo: "number", step: "0.01", min: "0" };

const PANTALLAS = {
  cultivos: {
    titulo: "Cultivos", nuevo: "Nuevo cultivo", editar: "Editar cultivo", exito: "Cultivo creado.", ruta: "/api/cultivos/", acciones: true,
    columnas: [["Cultivo", (f) => f.nombre], ["Tipo", (f) => TIPO_ETIQUETA[f.tipo] ?? f.tipo], ["Siembra", (f) => f.fecha_siembra], ["Superficie (ha)", (f) => num(f.superficie)]],
    campos: [
      { et: "Nombre", name: "nombre" },
      { et: "Tipo", name: "tipo", tipo: "select", opciones: TIPOS },
      { et: "Fecha de siembra", name: "fecha_siembra", tipo: "date" },
      { et: "Superficie (ha)", name: "superficie", ...decimal, min: "0.01" },
      { et: "ID del agricultor", name: "agricultor", tipo: "number", min: "1", soloAdmin: true },
    ],
  },
  inventario: {
    titulo: "Inventario", nuevo: "Nuevo insumo", editar: "Editar insumo", exito: "Insumo registrado.", ruta: "/api/inventario/", acciones: true, conCultivos: true,
    extra: (insumos) => [formularioMovimiento(insumos), historial(insumos)],
    columnas: [["Producto", (f) => f.producto], ["Cultivo", (f, c) => c.cultivos.get(f.cultivo)], ["Stock", (f) => `${num(f.cantidad)} ${f.unidad}`], ["Ingreso", (f) => f.fecha_ingreso]],
    campos: [
      { et: "Producto", name: "producto" },
      { et: "Cantidad inicial", name: "cantidad", ...decimal, soloCrear: true },
      { et: "Unidad", name: "unidad", tipo: "select", opciones: UNIDADES },
      { et: "Cultivo", name: "cultivo", tipo: "select", opciones: "cultivos" },
    ],
  },
  reportes: {
    titulo: "Reportes", nuevo: "Nuevo reporte", editar: "Editar reporte", exito: "Reporte registrado.", ruta: "/api/reportes/", acciones: true, conCultivos: true,
    columnas: [["Fecha", (f) => f.fecha_reporte], ["Cultivo", (f, c) => c.cultivos.get(f.cultivo)], ["Agua (m³)", (f) => num(f.uso_agua)], ["Fertilizantes (kg)", (f) => num(f.uso_fertilizantes)], ["Huella (kg CO₂e)", (f) => num(f.huella_carbono)]],
    campos: [
      { et: "Cultivo", name: "cultivo", tipo: "select", opciones: "cultivos" },
      { et: "Agua (m³)", name: "uso_agua", ...decimal },
      { et: "Fertilizantes (kg)", name: "uso_fertilizantes", ...decimal },
      { et: "Huella (kg CO₂e)", name: "huella_carbono", ...decimal },
      { et: "Fecha", name: "fecha_reporte", tipo: "date", value: hoy() },
    ],
  },
};

const COLUMNAS_MOVIMIENTO = [
  ["Fecha", (f) => new Date(f.fecha).toLocaleString("es-CL")],
  ["Tipo", (f) => MOVIMIENTO_ETIQUETA[f.tipo]],
  ["Cantidad", (f) => num(f.cantidad)],
  ["Motivo", (f) => f.motivo || "—"],
  ["Stock resultante", (f) => num(f.stock_resultante)],
];

const opcionesInsumos = (insumos) => insumos.map((f) => [f.id, `${f.producto} (${num(f.cantidad)} ${f.unidad})`]);

function formularioMovimiento(insumos) {
  const campos = [
    { et: "Insumo", name: "inventario", tipo: "select", ancho: true, opciones: opcionesInsumos(insumos) },
    { et: "Tipo", name: "tipo", tipo: "select", opciones: Object.entries(MOVIMIENTO_ETIQUETA) },
    { et: "Cantidad", name: "cantidad", ...decimal, min: "0.01" },
    { et: "Motivo (opcional)", name: "motivo", required: false },
  ];
  const enviar = async ({ inventario, ...cuerpo }) => {
    const movimiento = await api(`/api/inventario/${inventario}/movimientos/`, { metodo: "POST", cuerpo });
    return `Stock actualizado: ${num(movimiento.stock_resultante)}.`;
  };
  return formulario({ titulo: "Registrar movimiento de stock", etiqueta: "Registrar", campos, enviar });
}

function historial(insumos) {
  const selector = campo({ et: "Insumo", name: "insumo", tipo: "select", ancho: true, opciones: opcionesInsumos(insumos) });
  const select = selector.querySelector("select");
  const resultado = el("div");
  const cargar = async () => {
    try {
      const { filas } = await pagina(`/api/inventario/${select.value}/movimientos/`);
      resultado.replaceChildren(tabla({ columnas: COLUMNAS_MOVIMIENTO }, filas, {}));
    } catch (error) {
      resultado.replaceChildren(el("p", { className: "aviso error", textContent: error.message }));
    }
  };
  select.onchange = cargar;
  if (insumos.length) cargar();
  return el("section", { className: "tarjeta" }, el("h2", { textContent: "Historial de movimientos (últimos 20)" }), selector, resultado);
}

const enEdicion = (def) => (estado.edicion?.ruta === def.ruta ? estado.edicion.fila : null);

function editar(def, fila) {
  estado.edicion = { ruta: def.ruta, fila };
  render();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function cancelarEdicion() {
  estado.edicion = null;
  render();
}

function botonEliminar(def, fila) {
  const boton = el("button", { className: "btn sec mini peligro", type: "button", textContent: "Eliminar" });
  boton.onclick = async () => {
    if (!confirm("¿Eliminar este registro?")) return;
    try {
      await api(`${def.ruta}${fila.id}/`, { metodo: "DELETE" });
      mensajeFlash = "Registro eliminado.";
      render();
    } catch (error) {
      alert(error.message);
    }
  };
  return boton;
}

function acciones(def, fila) {
  const boton = el("button", { className: "btn sec mini", type: "button", textContent: "Editar" });
  boton.onclick = () => editar(def, fila);
  return el("td", {}, el("div", { className: "acciones" }, boton, botonEliminar(def, fila)));
}

function tabla(def, filas, ctx) {
  const celdas = (f) => def.columnas.map(([, valor]) => el("td", { textContent: valor(f, ctx) ?? "—" }));
  const encabezado = el("tr", {}, ...def.columnas.map(([titulo]) => el("th", { textContent: titulo })), def.acciones ? el("th") : null);
  const cuerpo = filas.map((f) => el("tr", {}, ...celdas(f), def.acciones ? acciones(def, f) : null));
  const vacio = filas.length ? null : el("p", { className: "sub vacio", textContent: "Sin registros todavía." });
  return el("div", { className: "tabla" }, el("table", {}, el("thead", {}, encabezado), el("tbody", {}, ...cuerpo)), vacio);
}

function paginador(pag) {
  if (!pag.anterior && !pag.siguiente) return null;
  const mover = (delta) => () => {
    estado.pagina += delta;
    render();
  };
  const boton = (texto, activo, delta) => el("button", { className: "btn sec", type: "button", textContent: texto, disabled: !activo, onclick: mover(delta) });
  return el("div", { className: "paginador" }, boton("← Anterior", pag.anterior, -1), el("span", { className: "sub", textContent: `Página ${estado.pagina} · ${pag.total} registros` }), boton("Siguiente →", pag.siguiente, 1));
}

function preparar(campoDef, ctx, fila) {
  const base = campoDef.opciones === "cultivos" ? { ...campoDef, opciones: [...ctx.cultivos] } : campoDef;
  return fila ? { ...base, inicial: String(fila[campoDef.name] ?? "") } : base;
}

async function crear(def, valores) {
  await api(def.ruta, { metodo: "POST", cuerpo: valores });
  return def.exito;
}

async function guardar(def, fila, valores) {
  await api(`${def.ruta}${fila.id}/`, { metodo: "PATCH", cuerpo: valores });
  estado.edicion = null;
  return "Cambios guardados.";
}

async function pantalla(def) {
  const [pag, cultivos, insumos] = await Promise.all([
    pagina(def.ruta, estado.pagina),
    def.conCultivos ? todos("/api/cultivos/") : [],
    def.extra ? todos(def.ruta) : [],
  ]);
  if (!pag.filas.length && estado.pagina > 1) {
    estado.pagina -= 1;
    return pantalla(def);
  }
  const ctx = { cultivos: new Map(cultivos.map((c) => [c.id, c.nombre])) };
  const fila = enEdicion(def);
  const campos = def.campos.filter((c) => (!c.soloAdmin || esAdmin()) && !(fila && c.soloCrear)).map((c) => preparar(c, ctx, fila));
  const enviar = fila ? (valores) => guardar(def, fila, valores) : (valores) => crear(def, valores);
  const form = formulario({ titulo: fila ? def.editar : def.nuevo, campos, enviar, etiqueta: fila ? "Guardar cambios" : "Guardar", cancelar: fila ? cancelarEdicion : null });
  return el("section", {}, el("h1", { textContent: def.titulo }), form, ...(def.extra ? def.extra(insumos) : []), tabla(def, pag.filas, ctx), paginador(pag));
}

const RUTAS = {
  resumen: ["Resumen", vistaResumen],
  cultivos: ["Cultivos", () => pantalla(PANTALLAS.cultivos)],
  inventario: ["Inventario", () => pantalla(PANTALLAS.inventario)],
  reportes: ["Reportes", () => pantalla(PANTALLAS.reportes)],
};

/* ---------- Estructura general y enrutado ---------- */
function vistaLogin() {
  const aviso = el("p", { role: "alert", className: "aviso" });
  const boton = el("button", { className: "btn", type: "submit", textContent: "Entrar" });
  const correo = campo({ et: "Correo electrónico", tipo: "email", name: "correo", autocomplete: "username" });
  const clave = campo({ et: "Contraseña", tipo: "password", name: "clave", autocomplete: "current-password" });
  const form = el("form", { className: "tarjeta login" }, el("img", { src: "logo.svg", alt: "", width: 56, height: 56 }), el("h1", { textContent: "AgroConnect" }), el("p", { className: "sub", textContent: "Gestión agrícola sostenible" }), correo, clave, boton, aviso);
  form.onsubmit = async (evento) => {
    evento.preventDefault();
    boton.disabled = true;
    try {
      await iniciarSesion(...[correo, clave].map((c) => c.querySelector("input").value));
      return render();
    } catch (error) {
      avisar(aviso, error.message, "error");
    }
    boton.disabled = false;
  };
  return el("div", { className: "centro" }, interruptorTema(), form);
}

function cabecera() {
  const salir = el("button", { className: "btn sec", type: "button", textContent: "Salir" });
  salir.onclick = () => {
    cerrarSesion();
    estado = { ruta: "", pagina: 1, edicion: null };
    location.hash = "";
    render();
  };
  return el("header", { className: "cabecera" }, el("img", { src: "logo.svg", alt: "", width: 32, height: 32 }), el("strong", { textContent: "AgroConnect" }), el("span", { className: "chip", textContent: sesionActual().rol }), el("span", { className: "espacio" }), interruptorTema(), salir);
}

function navegacion(actual) {
  const enlace = ([clave, [titulo]]) => el("a", { href: `#${clave}`, textContent: titulo, ...(clave === actual ? { "aria-current": "page" } : {}) });
  return el("nav", { "aria-label": "Principal", className: "nav" }, ...Object.entries(RUTAS).map(enlace));
}

function mostrarError(error, cuerpo) {
  if (error.estado === 401) return render();
  const reintentar = el("button", { className: "btn", type: "button", textContent: "Reintentar" });
  reintentar.onclick = render;
  cuerpo.replaceChildren(el("div", { className: "tarjeta" }, el("p", { className: "aviso error", role: "alert", textContent: error.message }), reintentar));
}

async function render() {
  const raiz = document.getElementById("app");
  if (!sesionActual()) return raiz.replaceChildren(vistaLogin());
  const hash = location.hash.slice(1);
  const ruta = Object.hasOwn(RUTAS, hash) ? hash : "resumen";
  if (ruta !== estado.ruta) estado = { ruta, pagina: 1, edicion: null };
  const cuerpo = el("main", {}, el("p", { className: "sub", textContent: "Cargando…" }));
  raiz.replaceChildren(cabecera(), el("div", { className: "cuerpo" }, navegacion(ruta), cuerpo));
  const flash = mensajeFlash;
  mensajeFlash = "";
  try {
    cuerpo.replaceChildren(await RUTAS[ruta][1]());
    if (flash) cuerpo.prepend(el("p", { className: "aviso ok", role: "status", textContent: flash }));
  } catch (error) {
    mostrarError(error, cuerpo);
  }
}

window.addEventListener("hashchange", render);
render();
