from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

POSITIVO = [MinValueValidator(Decimal("0.01"))]
NO_NEGATIVO = [MinValueValidator(Decimal("0"))]


class Agricultor(models.Model):
    """Productor registrado. Se vincula 1 a 1 con un usuario para autenticarse."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agricultor",
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=120)
    email = models.EmailField(max_length=150, unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "agricultores"

    def __str__(self):
        return self.nombre

    @property
    def propietario_id(self):
        return self.user_id


class Cultivo(models.Model):
    class Tipo(models.TextChoices):
        VID = "vid", "Vid"
        MAIZ = "maiz", "Maíz"
        TRIGO = "trigo", "Trigo"
        PALTO = "palto", "Palto"
        CEREZO = "cerezo", "Cerezo"
        OTRO = "otro", "Otro"

    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    fecha_siembra = models.DateField()
    superficie = models.DecimalField(
        max_digits=10, decimal_places=2, validators=POSITIVO, help_text="Hectáreas"
    )
    agricultor = models.ForeignKey(Agricultor, on_delete=models.CASCADE, related_name="cultivos")

    class Meta:
        ordering = ["nombre"]
        indexes = [models.Index(fields=["agricultor", "tipo"])]

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"

    @property
    def propietario_id(self):
        return self.agricultor.user_id


class Inventario(models.Model):
    class Unidad(models.TextChoices):
        KG = "kg", "Kilogramos"
        LTS = "lts", "Litros"
        UN = "un", "Unidades"

    producto = models.CharField(max_length=120)
    cantidad = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0"), validators=NO_NEGATIVO
    )
    unidad = models.CharField(max_length=10, choices=Unidad.choices, default=Unidad.KG)
    fecha_ingreso = models.DateField(default=timezone.localdate)
    cultivo = models.ForeignKey(Cultivo, on_delete=models.CASCADE, related_name="inventarios")

    class Meta:
        ordering = ["producto"]
        verbose_name_plural = "inventarios"
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gte=0), name="inventario_cantidad_no_negativa"),
        ]

    def __str__(self):
        return f"{self.producto}: {self.cantidad} {self.unidad}"

    @property
    def propietario_id(self):
        return self.cultivo.agricultor.user_id


class MovimientoInventario(models.Model):
    """Extensión justificada: registra entradas y salidas para validar el stock."""

    class Tipo(models.TextChoices):
        ENTRADA = "entrada", "Entrada"
        SALIDA = "salida", "Salida"

    inventario = models.ForeignKey(Inventario, on_delete=models.CASCADE, related_name="movimientos")
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2, validators=POSITIVO)
    stock_resultante = models.DecimalField(max_digits=12, decimal_places=2)
    motivo = models.CharField(max_length=255, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="movimiento_cantidad_positiva"),
        ]

    def __str__(self):
        return f"{self.tipo} {self.cantidad} -> {self.stock_resultante}"


class ReporteSostenibilidad(models.Model):
    cultivo = models.ForeignKey(Cultivo, on_delete=models.CASCADE, related_name="reportes")
    uso_agua = models.DecimalField(
        max_digits=12, decimal_places=2, validators=NO_NEGATIVO, help_text="Metros cúbicos"
    )
    uso_fertilizantes = models.DecimalField(
        max_digits=12, decimal_places=2, validators=NO_NEGATIVO, help_text="Kilogramos"
    )
    huella_carbono = models.DecimalField(
        max_digits=12, decimal_places=2, validators=NO_NEGATIVO, help_text="kg CO2e"
    )
    fecha_reporte = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-fecha_reporte", "-id"]
        verbose_name_plural = "reportes de sostenibilidad"
        indexes = [models.Index(fields=["cultivo", "fecha_reporte"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(uso_agua__gte=0, uso_fertilizantes__gte=0, huella_carbono__gte=0),
                name="reporte_valores_no_negativos",
            ),
        ]

    def __str__(self):
        return f"Reporte {self.fecha_reporte} - {self.cultivo}"

    @property
    def propietario_id(self):
        return self.cultivo.agricultor.user_id
