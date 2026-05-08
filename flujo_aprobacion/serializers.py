import pytz
from rest_framework import serializers
from OrdenSalida.models import OrdenesDetalleFlujoAprobacion, Log_Orden, DetalleOrdenSalida
from .models import FlujoAprobacion, FlujoAprobacionOE, OrdenesDetalleFlujoAprobacionOE
from django.utils import timezone


class FlujoAprobacionSerializer(serializers.ModelSerializer):
    orden = serializers.IntegerField(source='nivel_aprobacion')  # Cambiar nombre del campo
    planta = serializers.CharField(source='planta.Planta', read_only=True)
    tipo_orden = serializers.CharField(source='tipo_orden.nombre', read_only=True)
    perfil = serializers.CharField(source='perfil.nombre', read_only=True)

    class Meta:
        model = FlujoAprobacion
        fields = ['id', 'planta', 'tipo_orden', 'perfil',
                  'orden', 'activo', 'clave_requerimiento', 'monto']



class OrdenesDetalleFlujoAprobacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrdenesDetalleFlujoAprobacion
        fields = '__all__'

class Log_OrdenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Log_Orden
        fields = ['id', 'folio', 'usuario', 'descripcion', 'estatus', 'adjunto']

    def create(self, validated_data):
        return Log_Orden.objects.create(**validated_data)

    def update(self, instance, validated_data):
        instance.folio = validated_data.get('folio', instance.folio)
        instance.usuario = validated_data.get('usuario', instance.usuario)
        instance.descripcion = validated_data.get('descripcion', instance.descripcion)
        instance.estatus = validated_data.get('estatus', instance.estatus)
        instance.adjunto = validated_data.get('adjunto', instance.adjunto)
        instance.save()
        return instance


class FlujoAprobacionOESerializer(serializers.ModelSerializer):
    planta_nombre = serializers.CharField(source='planta.Planta', read_only=True)
    perfil_nombre = serializers.CharField(source='perfil.nombre', read_only=True)

    class Meta:
        model = FlujoAprobacionOE
        fields = ['id', 'nivel_aprobacion', 'horario', 'is_active', 'perfil', 'perfil_nombre', 'planta', 'planta_nombre']


class DetalleFlujoAprobacionOESerializer(serializers.ModelSerializer):
    Nombre_Aprobador = serializers.CharField(source='aprobador.name', read_only=True)
    NoNomina = serializers.CharField(source='aprobador.NoNomina', read_only=True)
    perfil_nombre = serializers.CharField(source='perfil_aprobador.nombre', read_only=True)
    planta_nombre = serializers.CharField(source='planta.Planta', read_only=True)
    aprobado = serializers.SerializerMethodField()
    fecha_estatus = serializers.SerializerMethodField()


    def get_fecha_estatus(self, obj):
        # Convertir fecha_estatus a la zona horaria local (America/Monterrey)
        if obj.fecha_estatus:
            tz = pytz.timezone('America/Monterrey')  # Zona horaria específica
            fecha_local = timezone.localtime(obj.fecha_estatus, tz)  # Convertir a la zona horaria local especificada
            return fecha_local.strftime('%Y-%m-%d %I:%M:%S %p')
        return None

    def get_aprobado(self, obj):
        # Retorna el estado de aprobación en palabras
        if obj.aprobado == 1:
            return "Aprobado"
        elif obj.aprobado == 0:
            return "Rechazado"
        elif obj.aprobado == 2:
            return "Pendiente"

    class Meta:
        model = OrdenesDetalleFlujoAprobacionOE
        fields = ['folio', 'perfil_aprobador', 'perfil_nombre', 'aprobador', 'aprobado', 'planta', 'planta_nombre', 'fecha_estatus', 'Nombre_Aprobador','NoNomina']

