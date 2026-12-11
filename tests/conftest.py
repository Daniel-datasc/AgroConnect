from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from core.models import Agricultor, Cultivo, Inventario, ReporteSostenibilidad

PASSWORD = "clave-de-prueba-segura-123"


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()


@pytest.fixture
def cliente():
    return APIClient()


def _crear_agricultor(nombre, email):
    usuario = get_user_model().objects.create_user(username=email, email=email, password=PASSWORD)
    return Agricultor.objects.create(user=usuario, nombre=nombre, email=email)


@pytest.fixture
def admin(db):
    return get_user_model().objects.create_user(
        username="admin@example.com", password=PASSWORD, is_staff=True, is_superuser=True
    )


@pytest.fixture
def maria(db):
    return _crear_agricultor("María Soto", "maria@example.com")


@pytest.fixture
def pedro(db):
    return _crear_agricultor("Pedro Rojas", "pedro@example.com")


def _crear_cultivo(agricultor, nombre):
    return Cultivo.objects.create(
        agricultor=agricultor, nombre=nombre, tipo="vid",
        fecha_siembra=date(2024, 1, 10), superficie=Decimal("5.00"),
    )


@pytest.fixture
def cultivo_maria(maria):
    return _crear_cultivo(maria, "Viñedo de María")


@pytest.fixture
def cultivo_pedro(pedro):
    return _crear_cultivo(pedro, "Viñedo de Pedro")


@pytest.fixture
def inventario_maria(cultivo_maria):
    return Inventario.objects.create(cultivo=cultivo_maria, producto="Fertilizante", cantidad=Decimal("100"), unidad="kg")


def crear_reporte(cultivo, agua, fert, huella, fecha):
    return ReporteSostenibilidad.objects.create(
        cultivo=cultivo, uso_agua=Decimal(agua), uso_fertilizantes=Decimal(fert),
        huella_carbono=Decimal(huella), fecha_reporte=fecha,
    )
