import logging

from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from . import selectors, services
from .models import Agricultor, Cultivo, Inventario, ReporteSostenibilidad
from .permissions import AdministradorOPropietario, EsAdministrador
from .serializers import (
    AgricultorSerializer,
    ParTokensSerializer,
    CultivoSerializer,
    InventarioSerializer,
    MovimientoSerializer,
    ReporteSerializer,
    ResumenQuerySerializer,
    ResumenSerializer,
)

seguridad = logging.getLogger("agroconnect.seguridad")


def _ip(request):
    return request.META.get("REMOTE_ADDR", "desconocida")


@extend_schema(exclude=True)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([])
def salud(request):
    """Comprobación de estado para el despliegue."""
    return Response({"estado": "ok"})


class LoginView(TokenObtainPairView):
    """Emite el par de tokens JWT. Limitado por tasa para frenar la fuerza bruta."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
    serializer_class = ParTokensSerializer

    def handle_exception(self, exc):
        if isinstance(exc, AuthenticationFailed):
            seguridad.warning("Inicio de sesión fallido desde %s", _ip(self.request))
        return super().handle_exception(exc)


class RegistroSeguridadMixin:
    def permission_denied(self, request, message=None, code=None):
        seguridad.warning(
            "Acceso denegado: usuario=%s método=%s ruta=%s ip=%s",
            request.user.pk, request.method, request.path, _ip(request),
        )
        super().permission_denied(request, message=message, code=code)


class AgroViewSet(RegistroSeguridadMixin, viewsets.ModelViewSet):
    """Base: autenticación obligatoria y alcance limitado al propietario."""

    permission_classes = [AdministradorOPropietario]
    ruta_propietario = ""

    def get_queryset(self):
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()
        return selectors.limitar_a_usuario(queryset, self.request.user, self.ruta_propietario)


class AgricultorViewSet(AgroViewSet):
    queryset = Agricultor.objects.all()
    serializer_class = AgricultorSerializer
    ruta_propietario = "user"
    search_fields = ["nombre", "email"]

    def get_permissions(self):
        if self.action in {"create", "destroy"}:
            return [EsAdministrador()]
        return super().get_permissions()


class CultivoViewSet(AgroViewSet):
    queryset = Cultivo.objects.select_related("agricultor")
    serializer_class = CultivoSerializer
    ruta_propietario = "agricultor__user"
    filterset_fields = ["agricultor", "tipo"]


class InventarioViewSet(AgroViewSet):
    queryset = Inventario.objects.select_related("cultivo__agricultor")
    serializer_class = InventarioSerializer
    ruta_propietario = "cultivo__agricultor__user"
    filterset_fields = ["cultivo", "unidad"]

    @extend_schema(request=MovimientoSerializer, responses=MovimientoSerializer(many=True))
    @action(detail=True, methods=["get", "post"], url_path="movimientos")
    def movimientos(self, request, pk=None):
        inventario = self.get_object()
        if request.method == "GET":
            return self._listar_movimientos(inventario)
        return self._registrar_movimiento(request, inventario)

    def _listar_movimientos(self, inventario):
        pagina = self.paginate_queryset(inventario.movimientos.all())
        return self.get_paginated_response(MovimientoSerializer(pagina, many=True).data)

    def _registrar_movimiento(self, request, inventario):
        serializer = MovimientoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            movimiento = services.registrar_movimiento(inventario.pk, **serializer.validated_data)
        except services.ReglaDeNegocioError as error:
            raise ValidationError({"cantidad": str(error)}) from error
        return Response(MovimientoSerializer(movimiento).data, status=status.HTTP_201_CREATED)


class ReporteViewSet(AgroViewSet):
    queryset = ReporteSostenibilidad.objects.select_related("cultivo__agricultor")
    serializer_class = ReporteSerializer
    ruta_propietario = "cultivo__agricultor__user"
    filterset_fields = {"cultivo": ["exact"], "fecha_reporte": ["gte", "lte"]}

    @extend_schema(parameters=[ResumenQuerySerializer], responses=ResumenSerializer)
    @action(detail=False, methods=["get"], url_path="resumen")
    def resumen(self, request):
        parametros = ResumenQuerySerializer(data=request.query_params)
        parametros.is_valid(raise_exception=True)
        datos = selectors.resumen_sostenibilidad(request.user, **parametros.validated_data)
        return Response(ResumenSerializer(datos).data)
