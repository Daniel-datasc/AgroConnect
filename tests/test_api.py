from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from core.models import Inventario
from tests.conftest import PASSWORD, crear_reporte

pytestmark = pytest.mark.django_db


def ids(respuesta):
    return {fila["id"] for fila in respuesta.json()["results"]}


# --- Autenticación -------------------------------------------------------------
def test_sin_token_la_api_responde_401(cliente):
    assert cliente.get("/api/cultivos/").status_code == 401


def test_login_jwt_entrega_tokens(cliente, maria):
    respuesta = cliente.post("/api/auth/token/", {"username": maria.email, "password": PASSWORD})
    assert respuesta.status_code == 200
    assert {"access", "refresh"} <= set(respuesta.json())


def test_login_con_clave_incorrecta_responde_401(cliente, maria):
    respuesta = cliente.post("/api/auth/token/", {"username": maria.email, "password": "incorrecta"})
    assert respuesta.status_code == 401


@pytest.mark.parametrize("fixture,rol", [("admin", "administrador"), ("maria", "agricultor")])
def test_login_informa_el_rol(cliente, request, fixture, rol):
    usuario = request.getfixturevalue(fixture)
    usuario = getattr(usuario, "user", usuario)
    datos = cliente.post("/api/auth/token/", {"username": usuario.username, "password": PASSWORD}).json()
    assert datos["rol"] == rol


# --- Roles y aislamiento ---------------------------------------------------------
def test_agricultor_solo_ve_sus_cultivos(cliente, maria, cultivo_maria, cultivo_pedro):
    cliente.force_authenticate(maria.user)
    assert ids(cliente.get("/api/cultivos/")) == {cultivo_maria.id}


def test_admin_ve_todos_los_cultivos(cliente, admin, cultivo_maria, cultivo_pedro):
    cliente.force_authenticate(admin)
    assert ids(cliente.get("/api/cultivos/")) == {cultivo_maria.id, cultivo_pedro.id}


def test_agricultor_no_accede_a_cultivo_ajeno(cliente, maria, cultivo_pedro):
    cliente.force_authenticate(maria.user)
    assert cliente.get(f"/api/cultivos/{cultivo_pedro.id}/").status_code == 404
    assert cliente.delete(f"/api/cultivos/{cultivo_pedro.id}/").status_code == 404


def test_agricultor_no_puede_crear_agricultores(cliente, maria):
    cliente.force_authenticate(maria.user)
    datos = {"nombre": "Nuevo", "email": "nuevo@example.com"}
    assert cliente.post("/api/agricultores/", datos).status_code == 403


def test_usuario_sin_perfil_de_agricultor_es_rechazado(cliente, django_user_model):
    sin_perfil = django_user_model.objects.create_user(username="x@example.com", password=PASSWORD)
    cliente.force_authenticate(sin_perfil)
    assert cliente.get("/api/cultivos/").status_code == 403


def test_admin_crea_agricultor_con_acceso(cliente, admin):
    cliente.force_authenticate(admin)
    datos = {"nombre": "Ana Pérez", "email": "ANA@example.com", "password": "una-clave-larga-123"}
    respuesta = cliente.post("/api/agricultores/", datos)
    assert respuesta.status_code == 201
    assert "password" not in respuesta.json()
    assert cliente.post("/api/auth/token/", {"username": "ana@example.com", "password": datos["password"]}).status_code == 200


def test_admin_filtra_cultivos_por_agricultor(cliente, admin, maria, cultivo_maria, cultivo_pedro):
    cliente.force_authenticate(admin)
    assert ids(cliente.get(f"/api/cultivos/?agricultor={maria.id}")) == {cultivo_maria.id}


# --- Validaciones de serializadores ------------------------------------------------
def test_cultivo_se_asigna_al_agricultor_autenticado(cliente, maria):
    cliente.force_authenticate(maria.user)
    datos = {"nombre": "Maíz", "tipo": "maiz", "fecha_siembra": "2025-01-01", "superficie": "3.5"}
    respuesta = cliente.post("/api/cultivos/", datos)
    assert respuesta.status_code == 201
    assert respuesta.json()["agricultor"] == maria.id


def test_agricultor_no_crea_cultivo_para_otro(cliente, maria, pedro):
    cliente.force_authenticate(maria.user)
    datos = {"nombre": "X", "tipo": "vid", "fecha_siembra": "2025-01-01", "superficie": "1", "agricultor": pedro.id}
    assert cliente.post("/api/cultivos/", datos).status_code == 400


@pytest.mark.parametrize("campo,valor", [("superficie", "0"), ("superficie", "-2"), ("tipo", "inexistente")])
def test_cultivo_rechaza_datos_invalidos(cliente, maria, campo, valor):
    cliente.force_authenticate(maria.user)
    datos = {"nombre": "X", "tipo": "vid", "fecha_siembra": "2025-01-01", "superficie": "1", campo: valor}
    assert cliente.post("/api/cultivos/", datos).status_code == 400


def test_cultivo_rechaza_fecha_futura(cliente, maria):
    cliente.force_authenticate(maria.user)
    futura = (timezone.localdate() + timedelta(days=5)).isoformat()
    datos = {"nombre": "X", "tipo": "vid", "fecha_siembra": futura, "superficie": "1"}
    assert cliente.post("/api/cultivos/", datos).status_code == 400


# --- Inventario y stock ------------------------------------------------------------
def test_movimientos_actualizan_el_stock(cliente, maria, inventario_maria):
    cliente.force_authenticate(maria.user)
    url = f"/api/inventario/{inventario_maria.id}/movimientos/"
    assert cliente.post(url, {"tipo": "entrada", "cantidad": "20"}).status_code == 201
    respuesta = cliente.post(url, {"tipo": "salida", "cantidad": "50"})
    assert respuesta.status_code == 201
    inventario_maria.refresh_from_db()
    assert inventario_maria.cantidad == Decimal("70.00")
    assert respuesta.json()["stock_resultante"] == "70.00"


def test_salida_mayor_al_stock_responde_400_y_no_cambia_el_stock(cliente, maria, inventario_maria):
    cliente.force_authenticate(maria.user)
    url = f"/api/inventario/{inventario_maria.id}/movimientos/"
    assert cliente.post(url, {"tipo": "salida", "cantidad": "100.01"}).status_code == 400
    inventario_maria.refresh_from_db()
    assert inventario_maria.cantidad == Decimal("100.00")


def test_no_se_modifica_la_cantidad_directamente(cliente, maria, inventario_maria):
    cliente.force_authenticate(maria.user)
    respuesta = cliente.patch(f"/api/inventario/{inventario_maria.id}/", {"cantidad": "999"})
    assert respuesta.status_code == 400


def test_agricultor_no_mueve_inventario_ajeno(cliente, pedro, inventario_maria):
    cliente.force_authenticate(pedro.user)
    url = f"/api/inventario/{inventario_maria.id}/movimientos/"
    assert cliente.post(url, {"tipo": "entrada", "cantidad": "5"}).status_code == 404


def test_inventario_rechaza_cantidad_negativa(cliente, maria, cultivo_maria):
    cliente.force_authenticate(maria.user)
    datos = {"producto": "Semilla", "cantidad": "-1", "unidad": "kg", "cultivo": cultivo_maria.id}
    assert cliente.post("/api/inventario/", datos).status_code == 400
    assert Inventario.objects.count() == 0


# --- Reportes y consultas avanzadas del ORM ----------------------------------------
def test_reporte_en_cultivo_ajeno_es_rechazado(cliente, maria, cultivo_pedro):
    cliente.force_authenticate(maria.user)
    datos = {"cultivo": cultivo_pedro.id, "uso_agua": "10", "uso_fertilizantes": "1", "huella_carbono": "5"}
    assert cliente.post("/api/reportes/", datos).status_code == 400


def test_resumen_agrega_con_filter_annotate_aggregate(cliente, admin, cultivo_maria, cultivo_pedro):
    crear_reporte(cultivo_maria, "100", "10", "40", date(2026, 1, 10))
    crear_reporte(cultivo_maria, "200", "20", "60", date(2026, 2, 10))
    crear_reporte(cultivo_pedro, "50", "5", "20", date(2026, 2, 15))
    cliente.force_authenticate(admin)
    datos = cliente.get("/api/reportes/resumen/").json()
    assert datos["totales"]["total_agua"] == "350.00"
    assert datos["totales"]["huella_promedio"] == "40.00"
    assert datos["totales"]["cultivos_activos"] == 2
    primero = datos["por_cultivo"][0]
    assert (primero["nombre"], primero["huella_promedio"], primero["total_reportes"]) == ("Viñedo de María", "50.00", 2)


def test_resumen_del_agricultor_solo_incluye_lo_suyo(cliente, maria, cultivo_maria, cultivo_pedro):
    crear_reporte(cultivo_maria, "100", "10", "40", date(2026, 1, 10))
    crear_reporte(cultivo_pedro, "999", "99", "99", date(2026, 1, 10))
    cliente.force_authenticate(maria.user)
    datos = cliente.get("/api/reportes/resumen/").json()
    assert datos["totales"]["total_agua"] == "100.00"
    assert len(datos["por_cultivo"]) == 1


def test_resumen_filtra_por_rango_de_fechas(cliente, admin, cultivo_maria):
    crear_reporte(cultivo_maria, "100", "10", "40", date(2026, 1, 10))
    crear_reporte(cultivo_maria, "200", "20", "60", date(2026, 3, 10))
    cliente.force_authenticate(admin)
    datos = cliente.get("/api/reportes/resumen/?desde=2026-03-01").json()
    assert datos["totales"]["total_agua"] == "200.00"


def test_resumen_rechaza_rango_invertido(cliente, admin):
    cliente.force_authenticate(admin)
    assert cliente.get("/api/reportes/resumen/?desde=2026-05-01&hasta=2026-01-01").status_code == 400


# --- Documentación y salud --------------------------------------------------------
def test_esquema_openapi_y_salud_responden(cliente):
    assert cliente.get("/api/schema/").status_code == 200
    assert cliente.get("/api/salud/").json() == {"estado": "ok"}
