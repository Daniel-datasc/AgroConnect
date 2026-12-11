"""Consultas de lectura (ORM). Todo el acceso a datos pasa por el ORM de Django,
que parametriza las consultas y evita la inyección SQL."""
from django.db.models import Avg, Count, F, Sum

from .models import Cultivo, Inventario, ReporteSostenibilidad
from .roles import es_admin


def limitar_a_usuario(queryset, usuario, ruta_propietario):
    """El administrador ve todo; el agricultor solo los registros que le pertenecen."""
    if es_admin(usuario):
        return queryset
    return queryset.filter(**{ruta_propietario: usuario})


def _filtrar_por_fecha(reportes, desde, hasta):
    candidatos = {"fecha_reporte__gte": desde, "fecha_reporte__lte": hasta}
    filtros = {campo: valor for campo, valor in candidatos.items() if valor}
    return reportes.filter(**filtros)


def resumen_sostenibilidad(usuario, desde=None, hasta=None):
    """Resumen con filter() + annotate() + aggregate(), limitado al alcance del usuario."""
    reportes = limitar_a_usuario(
        ReporteSostenibilidad.objects.all(), usuario, "cultivo__agricultor__user"
    )
    reportes = _filtrar_por_fecha(reportes, desde, hasta)
    cultivos = limitar_a_usuario(Cultivo.objects.all(), usuario, "agricultor__user")
    inventarios = limitar_a_usuario(Inventario.objects.all(), usuario, "cultivo__agricultor__user")

    totales = reportes.aggregate(
        total_reportes=Count("id"),
        total_agua=Sum("uso_agua"),
        total_fertilizantes=Sum("uso_fertilizantes"),
        huella_promedio=Avg("huella_carbono"),
    )
    totales["stock_total"] = inventarios.aggregate(total=Sum("cantidad"))["total"]
    totales["cultivos_activos"] = cultivos.count()

    por_cultivo = (
        reportes.values("cultivo_id", nombre=F("cultivo__nombre"))
        .annotate(
            total_agua=Sum("uso_agua"),
            total_fertilizantes=Sum("uso_fertilizantes"),
            huella_promedio=Avg("huella_carbono"),
            total_reportes=Count("id"),
        )
        .order_by("-huella_promedio")
    )
    return {"totales": totales, "por_cultivo": list(por_cultivo)}
