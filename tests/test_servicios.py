from decimal import Decimal

import pytest

from core.models import MovimientoInventario
from core.services import ReglaDeNegocioError, calcular_stock

ENTRADA = MovimientoInventario.Tipo.ENTRADA
SALIDA = MovimientoInventario.Tipo.SALIDA


def test_entrada_suma_al_stock():
    assert calcular_stock(Decimal("10"), ENTRADA, Decimal("5")) == Decimal("15")


def test_salida_resta_del_stock():
    assert calcular_stock(Decimal("10"), SALIDA, Decimal("4")) == Decimal("6")


def test_salida_mayor_al_stock_se_rechaza():
    with pytest.raises(ReglaDeNegocioError):
        calcular_stock(Decimal("10"), SALIDA, Decimal("10.01"))
