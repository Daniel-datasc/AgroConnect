from django.contrib import admin

from .models import Agricultor, Cultivo, Inventario, MovimientoInventario, ReporteSostenibilidad

admin.site.register([Agricultor, Cultivo, Inventario, MovimientoInventario, ReporteSostenibilidad])
