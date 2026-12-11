"""Lógica de negocio, separada de las vistas y de los serializadores."""
import logging

from django.contrib.auth import get_user_model
from django.db import transaction

from .models import Agricultor, Inventario, MovimientoInventario

logger = logging.getLogger("agroconnect.negocio")


class ReglaDeNegocioError(Exception):
    """Se incumple una regla de negocio (por ejemplo, stock insuficiente)."""


def usuario_existe(email):
    return get_user_model().objects.filter(username=email).exists()


def _crear_usuario(email, password):
    return get_user_model().objects.create_user(username=email, email=email, password=password)


@transaction.atomic
def crear_agricultor(datos, password=None):
    usuario = _crear_usuario(datos["email"], password) if password else None
    return Agricultor.objects.create(user=usuario, **datos)


def calcular_stock(actual, tipo, cantidad):
    if tipo == MovimientoInventario.Tipo.ENTRADA:
        return actual + cantidad
    if cantidad > actual:
        logger.warning("Salida rechazada: disponible=%s solicitado=%s", actual, cantidad)
        raise ReglaDeNegocioError(f"Stock insuficiente: disponible {actual}, solicitado {cantidad}.")
    return actual - cantidad


@transaction.atomic
def registrar_movimiento(inventario_id, tipo, cantidad, motivo=""):
    """Actualiza el stock de forma atómica; bloquea la fila para evitar carreras."""
    inventario = Inventario.objects.select_for_update().get(pk=inventario_id)
    inventario.cantidad = calcular_stock(inventario.cantidad, tipo, cantidad)
    inventario.save(update_fields=["cantidad"])
    return MovimientoInventario.objects.create(
        inventario=inventario,
        tipo=tipo,
        cantidad=cantidad,
        motivo=motivo,
        stock_resultante=inventario.cantidad,
    )
