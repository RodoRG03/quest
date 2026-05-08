from django.db import connection
from pytz import timezone
from rest_framework import serializers

# from Embarques.models import Embarques
from flujo_aprobacion.models import FlujoAprobacion
from usuario.models import CustomUser1
from usuario.views import ListarAreas
from .models import EncabezadoOrdenSalida, TipoOrden, EstatusOrdenSalida, OrdenPlanta, SubTipoOrden, CategoriaAdjunto, \
    MotivosAdjunto, AdjuntosOrdenes, DetalleOrdenSalida, Planta, Proveedor, Transportista, Sello, \
    ClaveRequerimiento, ImagenesAplicativo, VistaConteoOrdenes, OrdenesDetalleFlujoAprobacion, Motivos, Log_Orden


class EncabezadoOrdenSalidaSerializer(serializers.ModelSerializer):
    planta_Nombre = serializers.CharField(source='planta.Planta', read_only=True)
    tipo_orden_Nom = serializers.CharField(source='tipo_orden.nombre', read_only=True)
    estatus = serializers.CharField(source='estatus.nombre', read_only=True)
    Nombre_Cliente = serializers.SerializerMethodField()
    PlantaDestino = serializers.SerializerMethodField()
    usuario_creacion_Nom = serializers.SerializerMethodField()
    regresa = serializers.SerializerMethodField()
    cargo = serializers.SerializerMethodField()
    fecha_regreso = serializers.SerializerMethodField()
    subtipo_orden_nom = serializers.CharField(source='subtipo_orden.nombre', read_only=True)
    Nombre_solicitante = serializers.SerializerMethodField()
    desc_clave_req = serializers.SerializerMethodField()
    ClaveArea = serializers.SerializerMethodField()
    Area = serializers.SerializerMethodField()
    siguiente_aprobador = serializers.SerializerMethodField()
    fecha_creacion = serializers.SerializerMethodField()
    descripcion_logs = serializers.SerializerMethodField()
    nombre_logs = serializers.SerializerMethodField()
    PlantaDomicilio = serializers.SerializerMethodField()
    PlantaOrigen = serializers.SerializerMethodField()
    
    class Meta:
        model = EncabezadoOrdenSalida
        fields = [
            'id', 'folio', 'planta', 'planta_Nombre', 'tipo_orden', 'tipo_orden_Nom', 'subtipo_orden', 'subtipo_orden_nom',
            'Atencion_a', 'Motivo', 'Telefono', 'clave_requerimiento', 'desc_clave_req', 'cliente_proveedor', 'Nombre_Cliente',
            'rfc_proveedor', 'PlantaDestino', 'usuario_creacion_Nom', 'ClaveArea', 'Area',
            'Tolva', 'monto', 'fecha_orden_salida', 'regresa', 'cargo', 'fecha_regreso', 'estatus',
            'fecha_creacion', 'usuario_creacion', 'Nombre_solicitante', 'Comentarios', 'id_plantadestino',
            'siguiente_aprobador',  'descripcion_logs', 'nombre_logs', 'PlantaDomicilio', 'PlantaOrigen'
        ]

    def get_PlantaDomicilio(self, instance):
        if instance.id_plantadestino:
            planta = Planta.objects.filter(id=instance.id_plantadestino).first()
            try:
                if planta:
                    # mandar a llamar el sp y mandarle la planta
                    with connection.cursor() as cursor:
                        # Ejecutar el procedimiento almacenado
                        cursor.execute(
                            "EXEC ObtenerDomicilioPorIdPlantaDestino @id_planta_destino = %s",
                            [planta.id]
                        )
                        # Obtener el resultado
                        row = cursor.fetchone()
                        if row:  # Asegurarse de que se recibió un resultado
                            return row[0] if row[0] else 'NA'  # Asume que el SP retorna solo un campo (Domicilio)
                # return planta.Planta
            except Exception as e:
                # Manejo de errores (opcional)
                print(f"Error al ejecutar el procedimiento almacenado: {e}")
        return None

    def get_PlantaOrigen(self, instance):
        if instance.planta.id:
            planta = Planta.objects.filter(id=instance.planta.id).first()
            try:
                if planta:
                    # mandar a llamar el sp y mandarle la planta
                    with connection.cursor() as cursor:
                        # Ejecutar el procedimiento almacenado
                        cursor.execute(
                            "EXEC ObtenerDomicilioPorIdPlantaDestino @id_planta_destino = %s",
                            [planta.id]
                        )
                        # Obtener el resultado
                        row = cursor.fetchone()
                        if row:  # Asegurarse de que se recibió un resultado
                            return row[0] if row[0] else 'NA'  # Asume que el SP retorna solo un campo (Domicilio)
                # return planta.Planta
            except Exception as e:
                # Manejo de errores (opcional)
                print(f"Error al ejecutar el procedimiento almacenado: {e}")
        return None

    def get_descripcion_logs(self, obj):
        # Filtra los logs usando el `folio` del EncabezadoOrdenSalida
        logs = Log_Orden.objects.filter(folio=obj.folio, estatus=6)
        # Retorna solo las descripciones en una lista
        return [log.descripcion for log in logs]

    def get_nombre_logs(self, obj):
        # Filtra los logs usando el `folio` y `estatus` especificado
        logs = Log_Orden.objects.filter(folio=obj.folio, estatus=6)
        resultado = []

        for log in logs:
            # Busca el usuario en CustomUser1 usando el campo `NoNomina` que coincide con log.usuario
            usuario = CustomUser1.objects.filter(NoNomina=log.usuario).first()
            if usuario:
                resultado.append({
                    'name': usuario.name,
                    'descripcion': log.descripcion
                })
            else:
                resultado.append({
                    'name': '',  # o cualquier valor predeterminado
                    'descripcion': log.descripcion
                })

        return resultado

    def get_fecha_creacion(self, instance):
        # Define la zona horaria de México
        mexico_tz = timezone('America/Mexico_City')

        # Convierte la fecha de creación a la zona horaria de México
        fecha_creacion = instance.fecha_creacion.astimezone(mexico_tz)

        # Formatea la fecha en el formato deseado: YYYY-MM-DD HH:MM:SS AM/PM
        return fecha_creacion.strftime('%Y-%m-%d %I:%M:%S %p')

    # Métodos de campo personalizados
    def get_siguiente_aprobador(self, instance):
        folio = instance.folio
        tipo_orden_id = instance.tipo_orden.id
        planta = instance.planta.id

        # Obtener los id_flujo que coinciden con tipo_orden_id y id_plantadestino, y ordenarlos por nivel_aprobacion
        flujo_aprobaciones = FlujoAprobacion.objects.filter(tipo_orden_id=tipo_orden_id,
                                                            planta_id=planta).order_by(
            'nivel_aprobacion').values_list('id', flat=True)

        # Obtener el aprobador correspondiente al flujo de aprobación
        aprobador = (OrdenesDetalleFlujoAprobacion.objects
                     .filter(folio=folio)
                     .filter(aprobado=2)
                     .filter(id_flujo__in=flujo_aprobaciones)
                     .select_related('aprobador')
                     .values('aprobador__name')
                     .first())

        # si no existen registros
        if not OrdenesDetalleFlujoAprobacion.objects.filter(folio=folio,id_flujo__in=flujo_aprobaciones).exists():
            return "Pendiente de enviar flujo de aprobación"
        # Verificar si todos los registros tienen estatus 1 (aprobación concluida)
        if OrdenesDetalleFlujoAprobacion.objects.filter(folio=folio,id_flujo__in=flujo_aprobaciones).count() == OrdenesDetalleFlujoAprobacion.objects.filter(folio=folio,aprobado=1).count():
            return "Aprobación concluida"

        return aprobador['aprobador__name'] if aprobador else None

    def get_desc_clave_req(self, instance):
        if instance.clave_requerimiento:
            req = ClaveRequerimiento.objects.filter(id=instance.clave_requerimiento).first()
            if req:
                return req.Nombre
        return None

    def get_usuario_creacion_Nom(self, instance):
        if instance.usuario_creacion:
            user = CustomUser1.objects.filter(NoNomina=instance.usuario_creacion).first()
            if user:
                return user.name
        return None

    def get_Nombre_Cliente(self, instance):
        if instance.cliente_proveedor:
            proveedor = Proveedor.objects.filter(id=instance.cliente_proveedor).first()
            if proveedor:
                return proveedor.razon_social
        elif instance.id_plantadestino:
            planta = Planta.objects.filter(id=instance.id_plantadestino).first()
            return planta.Planta

        return None


    def get_PlantaDestino(self, instance):
        if instance.id_plantadestino:
            planta = Planta.objects.filter(id=instance.id_plantadestino).first()
            if planta:
                return planta.Planta
        return None

    def get_Nombre_solicitante(self, instance):
        no_nomina = instance.usuario_creacion
        usuario_solicitante = CustomUser1.objects.filter(NoNomina=no_nomina).first()
        if usuario_solicitante:
            return usuario_solicitante.name
        return None

    def get_regresa(self, instance):
        return "Sí" if instance.regresa else "No"

    def get_fecha_regreso(self, instance):
        return instance.fecha_regreso if instance.fecha_regreso is not None else "No"

    def get_cargo(self, instance):
        return "Sí" if instance.cargo else "No"

    def get_ClaveArea(self, instance):
        # Devuelve directamente la clave del área
        return instance.clavearea

    def get_Area(self, instance):
        # Obtener la lista de áreas utilizando el método auxiliar de la vista ListarAreas
        areas = ListarAreas().get_areas_dict()
        clave_area = instance.clavearea

        if clave_area in areas:
            return areas[clave_area].get('Area', "Descripción no encontrada")
        return "Descripción no encontrada"

class DetalleOrdenSalidaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleOrdenSalida
        fields = '__all__'


class CategoriaAdjuntoSerializer(serializers.ModelSerializer):

    class Meta:
        model = CategoriaAdjunto
        fields = '__all__'


# Agregue 'archivo_vigilancia', 'archivo_orden'
class AdjuntoOrdenesSerializer(serializers.ModelSerializer):
    motivo = serializers.SerializerMethodField()

    class Meta:
        model = AdjuntosOrdenes
        fields = ('id', 'folio', 'id_motivo', 'motivo', 'id_categoria', 'archivo_vigilancia', 'archivo_orden', 'archivo_rechazada', 'archivo_cerrada')

    def get_motivo(self, instance):
        if instance.id_motivo:
            return instance.id_motivo.motivo
        return None

class MotivosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Motivos
        fields = '__all__'


class EstatusOrdenSalidaSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstatusOrdenSalida
        fields = '__all__'


class OrdenSerializer(serializers.Serializer):
    id_tipoorden = serializers.IntegerField()


class OrdenPlantaSerializer(serializers.Serializer):
    id_planta = serializers.IntegerField()
    TipoOrden = OrdenSerializer(many=True)

    def create(self, validated_data):
        id_planta = validated_data.pop('id_planta')
        tipo_ordenes_data = validated_data.pop('TipoOrden')

        for tipo_orden_data in tipo_ordenes_data:
            id_tipoorden = tipo_orden_data['id_tipoorden']
            OrdenPlanta.objects.create(id_planta=id_planta, id_tipoorden=id_tipoorden)

        return validated_data


class OrdenSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoOrden
        fields = '__all__'


# Serializer para ELIMINAR ORDEN SEGUN LA PLANTA SELECCIONADA
class OrdenPlantaDeleteSerializer(serializers.Serializer):
    id_planta = serializers.IntegerField()
    TipoOrden = serializers.ListField(child=serializers.DictField())

    def validate_TipoOrden(self, value):
        for item in value:
            if 'id_tipoorden' not in item:
                raise serializers.ValidationError("Cada elemento en TipoOrden debe contener la clave 'id_tipoorden'.")
        return value


class OrdenDetSerializer(serializers.ModelSerializer):
    subtipos = serializers.SerializerMethodField()

    def get_subtipos(self, obj):
        subtipos = SubTipoOrden.objects.filter(tipo_orden=obj)
        serializer = SubTipoOrdenSerializer(subtipos, many=True)
        return serializer.data

    class Meta:
        model = TipoOrden
        fields = ['id', 'nombre', 'subtipos']


class SubTipoOrdenSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubTipoOrden
        fields = ['id', 'nombre', 'tipo_orden', 'planta']


class ProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        fields = '__all__'


class TransportistaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transportista
        fields = '__all__'


class SelloSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sello
        fields = '__all__'


class ClaveRequerimientoSerializer(serializers.ModelSerializer):
    SubTipoOrden_Nom = serializers.CharField(source='SubTipoOrden.nombre', read_only=True)


    class Meta:
        model = ClaveRequerimiento
        fields = ['id', 'Nombre', 'SubTipoOrden', 'SubTipoOrden_Nom']


class ImagenesAplicativoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImagenesAplicativo
        fields = '__all__'


class VistaConteoOrdenesSerializer(serializers.ModelSerializer):
    Planta = serializers.SerializerMethodField()
    Estatus = serializers.SerializerMethodField()
    class Meta:
        model = VistaConteoOrdenes
        fields = ['planta_id', 'Planta', 'estatus_id', 'Estatus', 'cantidad']

    def get_Planta(self, instance):
        if instance.planta_id:
            Nom_Planta = Planta.objects.filter(id=instance.planta_id).first()
            if Nom_Planta:
                return Nom_Planta.Planta
        return None
    def get_Estatus(self, instance):
        if instance.planta_id:
            Desc_Estatus = EstatusOrdenSalida.objects.filter(id=instance.estatus_id).first()
            if Desc_Estatus:
                return Desc_Estatus.nombre
        return None

class OrdenesDetalleFlujoAprobacionSerializer(serializers.ModelSerializer):
    perfil_aprobador = serializers.CharField(source='perfil_aprobador.nombre', read_only=True)
    aprobador = serializers.SerializerMethodField()
    aprobado = serializers.SerializerMethodField()
    fecha_estatus = serializers.SerializerMethodField()

    def get_aprobador(self, obj):
       # Obtiene el nombre completo del aprobador concatenando first_name y last_name
       return f"{obj.aprobador.name}"

    def get_aprobado(self, obj):
        # Retorna el estado de aprobación en palabras
        if obj.aprobado == 1:
            return "Aprobado"
        elif obj.aprobado == 0:
            return "Rechazado"
        elif obj.aprobado == 2:
            return "Pendiente"

    def get_fecha_estatus(self, instance):
        # Define la zona horaria de México
        mexico_tz = timezone('America/Mexico_City')

        # Verifica si 'fecha_estatus' no es None
        if instance.fecha_estatus:
            # Convierte la fecha de creación a la zona horaria de México
            fecha_estatus = instance.fecha_estatus.astimezone(mexico_tz)

            # Formatea la fecha en el formato deseado: YYYY-MM-DD HH:MM:SS AM/PM
            return fecha_estatus.strftime('%Y-%m-%d %I:%M:%S %p')
        else:
            fecha_estatus=''

            return fecha_estatus


    class Meta:
        model = OrdenesDetalleFlujoAprobacion
        fields = ['id', 'folio', 'orden', 'perfil_aprobador', 'aprobador', 'aprobado', 'planta', 'id_flujo',
                  'fecha_estatus']

class MotivosAdjuntoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MotivosAdjunto
        fields = '__all__'
