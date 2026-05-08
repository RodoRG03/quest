from rest_framework import serializers

from OrdenSalida.models import Transportista
from usuario.models import Planta
from .models import Embarques, TransportistaEmbarques, TamanoUnidades, Empaque, Incoterm, DocumentosClientes, \
    ClienteContenedores, FacturacionEmpaque, EstandarPack, Proveedor, Clientes, Procesos, CertificadoOrigen, Documento, \
    EncabezadoEmbarque, EstatusEmbarques, ItemQR, DetalleEmbarque, Fotografia, InformacionDocumentos, MotivosFotografia, \
    CatalogoLeyenda

from rest_framework import serializers
from .models import Embarques

def obtener_nombre_linea_transportista(linea_transportista):
    # Aquí deberías tener la lógica para obtener el nombre de la línea transportista
    # Por ejemplo, una consulta a la base de datos
    try:
        linea = Transportista.objects.get(id=int(linea_transportista))
        return linea.razon_social
    except Transportista.DoesNotExist:
        return None
class EmbarqueSerializer(serializers.ModelSerializer):
    nombre_sello = serializers.CharField(source='sello.sello', read_only=True)
    nombre_linea_transportista = serializers.SerializerMethodField()

    class Meta:
        model = Embarques
        fields = ['id', 'folio', 'placas', 'sello', 'nombre_sello', 'caja', 'linea_transportista', 'nombre_linea_transportista', 'nombre_operador', 'peso', 'autorizacion_semarnat', 'permiso_comunicaciones']

    def get_nombre_linea_transportista(self, obj):
        return obtener_nombre_linea_transportista(obj.linea_transportista)


class TransportistaSerializer(serializers.ModelSerializer):

    class Meta:
        model = TransportistaEmbarques
        fields = '__all__'


class TamanoUnidadSerializer(serializers.ModelSerializer):

    class Meta:
        model = TamanoUnidades
        fields = '__all__'


class EmpaqueSerializer(serializers.ModelSerializer):

    class Meta:
        model = Empaque
        fields = '__all__'


class IncotermSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incoterm
        fields = '__all__'


class DocumentosClientesSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentosClientes
        fields = '__all__'


class ClientesContenedoresSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClienteContenedores
        fields = '__all__'


class FacturacionEmpaqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacturacionEmpaque
        fields = '__all__'


class EstandarPackSerializer(serializers.ModelSerializer):
    Empaque_Descripcion = serializers.CharField(source='TipoEmp.Descripcion', read_only=True)
    #Empaque_Descripcion = serializers.CharField(source='TipoEmp.Descripcion', read_only=True)
    class Meta:
        model = EstandarPack
        fields = '__all__'


class ProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        fields = '__all__'


class ClientesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clientes
        fields = '__all__'


class ProcesosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Procesos
        fields = '__all__'


class DocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Documento
        fields = '__all__'


class CertificadoOrigenSerializer(serializers.ModelSerializer):
    documentos = serializers.SerializerMethodField()
    documentos1 = serializers.SerializerMethodField()
    documentos2 = serializers.SerializerMethodField()

    class Meta:
        model = CertificadoOrigen
        fields = '__all__'

    def get_documentos(self, obj):
        documentos_activos = obj.documentos.filter(is_active=True)
    def get_documentos1(self, obj):
        documentos_activos = obj.documentos.filter(is_active=True, tipo_doc=1)
        return DocumentoSerializer(documentos_activos, many=True).data

    def get_documentos2(self, obj):
        documentos_activos = obj.documentos.filter(is_active=True, tipo_doc=2)
        return DocumentoSerializer(documentos_activos, many=True).data


class EstatusEmbarquesSerializer(serializers.ModelSerializer):

    class Meta:
        model = EstatusEmbarques
        fields = '__all__'



class EncabezadoEmbarqueSerializer(serializers.ModelSerializer):
    nombre_estatus = serializers.SerializerMethodField()
    nombre_transportista = serializers.SerializerMethodField()

    class Meta:
        model = EncabezadoEmbarque
        fields = '__all__'

    def get_nombre_estatus(self, obj):
        # Devuelve el valor del nombre del estatus si existe, de lo contrario devuelve una cadena vacía
        return obj.estatus.nombre if obj.estatus and obj.estatus.nombre else ""

    def get_nombre_transportista(self, obj):
        # Devuelve el valor del nombre del estatus si existe, de lo contrario devuelve una cadena vacía
        return obj.transporte.Transportista if obj.transporte else None



class ItemQRSerializer(serializers.ModelSerializer):

    class Meta:
        model = ItemQR
        fields = '__all__'


class DetalleEmbarqueSerializer(serializers.ModelSerializer):

    class Meta:
        model = DetalleEmbarque
        fields = '__all__'


class MotivosFotografiaSerializer(serializers.ModelSerializer):

    class Meta:
        model = MotivosFotografia
        fields = '__all__'


class FotografiaSerializer(serializers.ModelSerializer):
    motivo_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Fotografia
        fields = '__all__'

    def get_motivo_nombre(self, instance):
        if instance.motivo:  # Verificar que existe el motivo relacionado
            return instance.motivo.motivo  # Acceder al campo 'motivo' del objeto MotivosFotografia
        return None


class InfomarcionDocumentosSerializer(serializers.ModelSerializer):
    nombre_transporte = serializers.SerializerMethodField()
    nombre_unidad = serializers.SerializerMethodField()

    class Meta:
        model = InformacionDocumentos
        fields = '__all__'

    def get_nombre_transporte(self, instance):
        if instance.transporte:
            #nombre = TransportistaEmbarques.objects.filter(id=instance.estatus).first()
            if TransportistaEmbarques.objects.filter(id=instance.transporte).exists():
                nombre = TransportistaEmbarques.objects.get(id=instance.transporte)
                return nombre.Transportista
        return None

    def get_nombre_unidad(self, instance):
        if instance.unidad:
            #nombre = TransportistaEmbarques.objects.filter(id=instance.estatus).first()
            if TamanoUnidades.objects.filter(id=instance.unidad).exists():
                nombre = TamanoUnidades.objects.get(id=instance.unidad)
                return nombre.Unit
        return None


class CatalogoLeyendaSerializer(serializers.ModelSerializer):

    class Meta:
        model = CatalogoLeyenda
        fields = '__all__'

