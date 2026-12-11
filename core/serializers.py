from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from . import services
from .models import (
    Agricultor,
    Cultivo,
    Inventario,
    MovimientoInventario,
    ReporteSostenibilidad,
)
from .roles import agricultor_de, es_admin
from .selectors import limitar_a_usuario

validar_telefono = RegexValidator(r"^\+?[0-9 ]{8,15}$", "Formato de teléfono no válido.")


def validar_no_futura(valor):
    if valor > timezone.localdate():
        raise serializers.ValidationError("La fecha no puede ser futura.")
    return valor


class AgricultorVisibleField(serializers.PrimaryKeyRelatedField):
    """Solo acepta agricultores visibles para el usuario autenticado."""

    def get_queryset(self):
        return limitar_a_usuario(Agricultor.objects.all(), self.context["request"].user, "user")


class CultivoVisibleField(serializers.PrimaryKeyRelatedField):
    """Solo acepta cultivos visibles para el usuario autenticado."""

    def get_queryset(self):
        return limitar_a_usuario(Cultivo.objects.all(), self.context["request"].user, "agricultor__user")


class AgricultorSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, required=False, trim_whitespace=False, style={"input_type": "password"}
    )

    class Meta:
        model = Agricultor
        fields = ["id", "nombre", "email", "telefono", "direccion", "password"]
        extra_kwargs = {"telefono": {"validators": [validar_telefono]}}

    def validate_email(self, valor):
        return valor.lower()

    def validate_password(self, valor):
        validate_password(valor)
        return valor

    def validate(self, attrs):
        if self.instance is not None:
            attrs.pop("password", None)
            return attrs
        if attrs.get("password") and services.usuario_existe(attrs["email"]):
            raise serializers.ValidationError({"email": "Ya existe un usuario con ese correo."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        return services.crear_agricultor(validated_data, password)


class CultivoSerializer(serializers.ModelSerializer):
    agricultor = AgricultorVisibleField(queryset=Agricultor.objects.all(), required=False)

    class Meta:
        model = Cultivo
        fields = ["id", "nombre", "tipo", "fecha_siembra", "superficie", "agricultor"]
        extra_kwargs = {"fecha_siembra": {"validators": [validar_no_futura]}}

    def validate(self, attrs):
        if self.instance is not None or "agricultor" in attrs:
            return attrs
        usuario = self.context["request"].user
        if es_admin(usuario):
            raise serializers.ValidationError({"agricultor": "Este campo es obligatorio."})
        attrs["agricultor"] = agricultor_de(usuario)
        return attrs


class InventarioSerializer(serializers.ModelSerializer):
    cultivo = CultivoVisibleField(queryset=Cultivo.objects.all())

    class Meta:
        model = Inventario
        fields = ["id", "producto", "cantidad", "unidad", "fecha_ingreso", "cultivo"]
        extra_kwargs = {"fecha_ingreso": {"validators": [validar_no_futura]}}

    def validate_cantidad(self, valor):
        if self.instance is not None and valor != self.instance.cantidad:
            raise serializers.ValidationError(
                "El stock solo se modifica registrando movimientos en /movimientos/."
            )
        return valor


class MovimientoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovimientoInventario
        fields = ["id", "tipo", "cantidad", "motivo", "stock_resultante", "fecha"]
        read_only_fields = ["id", "stock_resultante", "fecha"]


class ReporteSerializer(serializers.ModelSerializer):
    cultivo = CultivoVisibleField(queryset=Cultivo.objects.all())

    class Meta:
        model = ReporteSostenibilidad
        fields = ["id", "cultivo", "uso_agua", "uso_fertilizantes", "huella_carbono", "fecha_reporte"]
        extra_kwargs = {"fecha_reporte": {"validators": [validar_no_futura]}}


class ResumenQuerySerializer(serializers.Serializer):
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)

    def validate(self, attrs):
        desde, hasta = attrs.get("desde"), attrs.get("hasta")
        if desde and hasta and desde > hasta:
            raise serializers.ValidationError("'desde' no puede ser posterior a 'hasta'.")
        return attrs


def _decimal():
    return serializers.DecimalField(max_digits=16, decimal_places=2, allow_null=True)


class TotalesSerializer(serializers.Serializer):
    cultivos_activos = serializers.IntegerField()
    total_reportes = serializers.IntegerField()
    total_agua = _decimal()
    total_fertilizantes = _decimal()
    huella_promedio = _decimal()
    stock_total = _decimal()


class ResumenCultivoSerializer(serializers.Serializer):
    cultivo_id = serializers.IntegerField()
    nombre = serializers.CharField()
    total_reportes = serializers.IntegerField()
    total_agua = _decimal()
    total_fertilizantes = _decimal()
    huella_promedio = _decimal()


class ResumenSerializer(serializers.Serializer):
    totales = TotalesSerializer()
    por_cultivo = ResumenCultivoSerializer(many=True)


class ParTokensSerializer(TokenObtainPairSerializer):
    """Agrega el rol y el nombre a la respuesta del login para que el front end adapte la vista."""

    def validate(self, attrs):
        datos = super().validate(attrs)
        datos["rol"] = "administrador" if es_admin(self.user) else "agricultor"
        datos["nombre"] = getattr(agricultor_de(self.user), "nombre", self.user.get_username())
        return datos
