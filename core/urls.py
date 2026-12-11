from rest_framework.routers import DefaultRouter

from .views import AgricultorViewSet, CultivoViewSet, InventarioViewSet, ReporteViewSet

router = DefaultRouter()
router.register("agricultores", AgricultorViewSet, basename="agricultor")
router.register("cultivos", CultivoViewSet, basename="cultivo")
router.register("inventario", InventarioViewSet, basename="inventario")
router.register("reportes", ReporteViewSet, basename="reporte")

urlpatterns = router.urls
