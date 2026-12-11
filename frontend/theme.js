(function () {
  var guardado = null;
  try { guardado = localStorage.getItem("agro.tema"); } catch (e) { /* sin almacenamiento */ }
  var oscuro = window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = guardado || (oscuro ? "dark" : "light");
})();
