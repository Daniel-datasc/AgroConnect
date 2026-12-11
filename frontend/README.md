# AgroConnect: front end

Aplicación estática en HTML, CSS y JavaScript puro (módulos ES), sin compilación. Consume la API de AgroConnect.

- Responsiva: barra inferior en celular, menú lateral en computador.
- Modo claro y oscuro con interruptor (recuerda la elección; usa la preferencia del sistema la primera vez).
- Pantallas: inicio de sesión, resumen de sostenibilidad, cultivos, inventario (movimientos de stock e historial) y reportes. Las listas están paginadas y los registros se pueden crear, editar y eliminar.
- Administrador y agricultor usan las mismas pantallas; la API entrega a cada uno solo lo que le corresponde.

## Seguridad

- Todo dato de la API se inserta con `textContent`, nunca con `innerHTML` (protección frente a XSS).
- Política CSP en `index.html`: solo scripts y estilos propios.
- Los tokens JWT se guardan en `sessionStorage` (se borran al cerrar la pestaña). Es un compromiso: el token queda accesible a JavaScript, por lo que la protección frente a XSS es esencial.

## Probar en local

    # Terminal 1: API (en la carpeta del proyecto, con el entorno virtual activo)
    CORS_ALLOWED_ORIGINS=http://localhost:5500 DEBUG=true python manage.py runserver 8000

    # Terminal 2: front end
    cd frontend && python3 -m http.server 5500

Abre http://localhost:5500. Los módulos ES no funcionan abriendo el archivo con `file://`.

## Desplegar (Render, sitio estático)

1. Edita `config.js` y reemplaza `API_REMOTA` por la URL de la API desplegada. En local sigue usando `http://localhost:8000` solo.
2. En Render: New, Static Site, mismo repositorio, directorio raíz `frontend`, sin comando de build y directorio de publicación `.` (revisa los nombres exactos de los campos en la interfaz).
3. Agrega la URL del sitio (sin barra final) a `CORS_ALLOWED_ORIGINS` en el servicio de la API y vuelve a desplegar.
