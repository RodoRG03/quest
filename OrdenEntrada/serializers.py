from rest_framework import serializers

from OrdenEntrada.models import TransportLine, HorarioPlanta, Documentacion, AdjuntosFactura, \
    AdjuntosRemision, AdjuntosPaqueteria, AdjuntosRetornoMaterial, Paqueteria, Transportista, \
    TipoArchivoOrdenes, OrdenEntrada, ArchivoOrden, EstatusOE, PersonaRecibe
from OrdenSalida.models import Proveedor
from usuario.models import CustomUser1


class TransportLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportLine
        fields = '__all__'

class PersonaRecibeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonaRecibe
        fields = ['id', 'nombre', 'correo', 'nomina', 'clave_planta', 'create_by']

class HorarioPlantaSerializer(serializers.ModelSerializer):
    planta_nombre = serializers.SerializerMethodField()
    planta_id = serializers.SerializerMethodField()

    class Meta:
        model = HorarioPlanta
        fields = ['hora_inicio', 'hora_fin', 'planta_nombre', 'is_active', 'id', 'planta_id']

    def get_planta_nombre(self, obj):
        return obj.planta.Planta
    def get_planta_id(self, obj):
        return obj.planta.id

class AdjuntosFacturaSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdjuntosFactura
        fields = '__all__'


class AdjuntosRemisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdjuntosRemision
        fields = '__all__'


class AdjuntosPaqueteriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdjuntosPaqueteria
        fields = '__all__'


class AdjuntosRetornoMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdjuntosRetornoMaterial
        fields = '__all__'


class PaqueteriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paqueteria
        fields = '__all__'


class TransportistaSerializer(serializers.ModelSerializer):
    nombre_estatus = serializers.SerializerMethodField()
    nombre_creador = serializers.SerializerMethodField()
    nombre_proveedor = serializers.SerializerMethodField()
    planta_nombre = serializers.ReadOnlyField(source='planta.Planta')
    facturas = serializers.SerializerMethodField()
    remisiones = serializers.SerializerMethodField()
    paqueterias = serializers.SerializerMethodField()
    retorno_material = serializers.SerializerMethodField()
    paqueteria_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Transportista
        fields = '__all__'

        def create(self, validated_data):
            planta = validated_data['planta']
            fecha_creacion = validated_data.get('fecha_creacion')

            # Determinar si la entrada está fuera de horario
            fuera_de_horario = not self.esta_en_horario(planta, fecha_creacion)
            validated_data['fuera_de_horario'] = fuera_de_horario

            # Generar el folio
            folio = self.generar_folio(planta)
            validated_data['folio'] = folio

            return super().create(validated_data)

        def esta_en_horario(self, planta, fecha_creacion):
            # Obtener los horarios de la planta para el día de la semana
            horarios = HorarioPlanta.objects.filter(planta=planta)

            # Verificar si la hora de entrada está dentro de algún horario
            for horario in horarios:
                if horario.hora_inicio <= fecha_creacion.time() <= horario.hora_fin:
                    return True
            return False

        def generar_folio(self, planta):
            from datetime import datetime
            ahora = datetime.now()
            year = ahora.strftime("%Y")
            mes = ahora.strftime("%m")

            # Contar las órdenes del mismo mes y planta para generar el consecutivo
            contador = Transportista.objects.filter(planta=planta, fecha_creacion__year=year,
                                                   fecha_creacion__month=mes).count()
            consecutivo = f"{contador + 1:04d}"  # Formato de 4 dígitos

            return f"{planta.codigo}-{year}-{mes}-{consecutivo}"

    def get_nombre_estatus(self, instance):
        if instance.estatus:
            est = EstatusOE.objects.filter(id=instance.estatus).first()
            if est:
                return est.nombre
        return None
    def get_nombre_creador(self, instance):
        if instance.create_by:
            nom = CustomUser1.objects.filter(NoNomina=instance.create_by).first()
            if nom:
                return nom.name
        return None

    def get_nombre_proveedor(self, instance):
        if instance.proveedor:
            nom = Proveedor.objects.filter(id=instance.proveedor.id).first()
            if nom:
                return nom.razon_social
        return None

    def get_facturas(self, obj):
        # Filtrar las facturas que coinciden con el folio del transportista
        facturas = AdjuntosFactura.objects.filter(Folio=obj.folio)
        return AdjuntosFacturaSerializer(facturas, many=True).data

    def get_remisiones(self, obj):
        # Filtrar las facturas que coinciden con el folio del transportista
        remisiones = AdjuntosRemision.objects.filter(Folio=obj.folio)
        return AdjuntosRemisionSerializer(remisiones, many=True).data

    def get_paqueterias(self, obj):
        # Filtrar las facturas que coinciden con el folio del transportista
        paqueteria = AdjuntosPaqueteria.objects.filter(Folio=obj.folio)
        return AdjuntosPaqueteriaSerializer(paqueteria, many=True).data

    def get_retorno_material(self, obj):
        # Filtrar las facturas que coinciden con el folio del transportista
        retorno_material = AdjuntosRetornoMaterial.objects.filter(Folio=obj.folio)
        return AdjuntosRetornoMaterialSerializer(retorno_material, many=True).data

    def get_paqueteria_nombre(self, instance):
        if instance.paqueteria:
            nom = Paqueteria.objects.filter(id=instance.paqueteria).first()
            if nom:
                return nom.Clave
        return None

class TipoArchivoOrdenesSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoArchivoOrdenes
        fields = '__all__'


class ArchivoOrdenSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArchivoOrden
        fields = '__all__'

class OrdenEntradaSerializer(serializers.ModelSerializer):
    archivos = ArchivoOrdenSerializer(many=True, read_only=True)
    class Meta:
        model = OrdenEntrada
        fields = '__all__'


# SERIALIZERS DANIEL VILLARREAL GONZALEZ

class DocumentacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Documentacion
        fields = '__all__'




