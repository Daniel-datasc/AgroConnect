"""Crea un administrador, dos agricultores y datos de ejemplo (idempotente).

Las contraseñas no están en el código: se leen de la variable DEMO_PASSWORD.
"""
import os
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from core import services
from core.models import Agricultor, Cultivo, Inventario, MovimientoInventario, ReporteSostenibilidad

EMAIL_ADMIN = "admin@example.com"

AGRICULTORES = [
    {
        "nombre": "María Soto",
        "email": "maria.soto@example.com",
        "telefono": "+56 9 1111 2222",
        "direccion": "Parcela 12, Colchagua",
        "cultivos": [
            {"nombre": "Viñedo Norte", "tipo": "vid", "fecha_siembra": date(2021, 9, 15), "superficie": "12.50",
             "inventario": ("Fertilizante NPK", "180.00", "kg"),
             "reportes": [("1200.00", "95.00", "410.00", date(2026, 10, 1)), ("1350.00", "88.00", "395.00", date(2026, 11, 1))]},
            {"nombre": "Maíz Parcela 2", "tipo": "maiz", "fecha_siembra": date(2026, 9, 5), "superficie": "8.00",
             "inventario": ("Semilla de maíz", "60.00", "kg"),
             "reportes": [("800.00", "60.00", "295.00", date(2026, 11, 1))]},
        ],
    },
    {
        "nombre": "Pedro Rojas",
        "email": "pedro.rojas@example.com",
        "telefono": "+56 9 3333 4444",
        "direccion": "Camino Viejo s/n, Ñuble",
        "cultivos": [
            {"nombre": "Trigo Sur", "tipo": "trigo", "fecha_siembra": date(2026, 6, 20), "superficie": "20.00",
             "inventario": ("Herbicida", "40.00", "lts"),
             "reportes": [("1500.00", "120.00", "322.00", date(2026, 11, 1))]},
        ],
    },
]


class Command(BaseCommand):
    help = "Carga usuarios y datos de demostración."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            raise CommandError("Define la variable de entorno DEMO_PASSWORD.")
        self._crear_admin(password)
        for datos in AGRICULTORES:
            agricultor = self._crear_agricultor(datos, password)
            self._crear_cultivos(agricultor, datos["cultivos"])
        self.stdout.write(self.style.SUCCESS("Datos de demostración listos."))

    def _crear_admin(self, password):
        usuario, creado = get_user_model().objects.get_or_create(
            username=EMAIL_ADMIN,
            defaults={"email": EMAIL_ADMIN, "is_staff": True, "is_superuser": True},
        )
        if creado:
            usuario.set_password(password)
            usuario.save()

    def _crear_agricultor(self, datos, password):
        existente = Agricultor.objects.filter(email=datos["email"]).first()
        if existente:
            return existente
        campos = {clave: datos[clave] for clave in ("nombre", "email", "telefono", "direccion")}
        return services.crear_agricultor(campos, password)

    def _crear_cultivos(self, agricultor, cultivos):
        for datos in cultivos:
            cultivo, creado = Cultivo.objects.get_or_create(
                agricultor=agricultor,
                nombre=datos["nombre"],
                defaults={
                    "tipo": datos["tipo"],
                    "fecha_siembra": datos["fecha_siembra"],
                    "superficie": Decimal(datos["superficie"]),
                },
            )
            if creado:
                self._crear_detalle(cultivo, datos)

    def _crear_detalle(self, cultivo, datos):
        producto, cantidad, unidad = datos["inventario"]
        inventario = Inventario.objects.create(
            cultivo=cultivo, producto=producto, cantidad=Decimal(cantidad), unidad=unidad
        )
        services.registrar_movimiento(
            inventario.pk, MovimientoInventario.Tipo.SALIDA, Decimal("10.00"), "Aplicación inicial"
        )
        for agua, fertilizante, huella, fecha in datos["reportes"]:
            ReporteSostenibilidad.objects.create(
                cultivo=cultivo,
                uso_agua=Decimal(agua),
                uso_fertilizantes=Decimal(fertilizante),
                huella_carbono=Decimal(huella),
                fecha_reporte=fecha,
            )
