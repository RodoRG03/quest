import os
from django.db import models
from usuario.models import Planta, CustomUser1, Perfil
from pytz import timezone

class TipoOrdenManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(activo=True)


class TipoOrden(models.Model):
    nombre = models.CharField(max_length=50)
    activo = models.BooleanField(default=True)

    # Asignar el Manager personalizado al modelo
    objects = TipoOrdenManager()

    class Meta:
        ordering = ['nombre']


class SubTipoOrden(models.Model):
    tipo_orden = models.ForeignKey(TipoOrden, on_delete=models.PROTECT)
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    nombre = models.CharField(max_length=50)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']


class EstatusOrdenSalida(models.Model):
    nombre = models.CharField(max_length=60)
    descripcion = models.TextField()

class EncabezadoOrdenSalida(models.Model):
    folio = models.CharField(max_length=50)
    tipo_orden = models.ForeignKey(TipoOrden, on_delete=models.PROTECT)
    subtipo_orden = models.ForeignKey(SubTipoOrden, on_delete=models.PROTECT, null=True)
    clavearea = models.CharField(max_length=10, null=True)
    Atencion_a = models.CharField(max_length=50, null=True)
    Motivo = models.CharField(max_length=50, null=True)
    Telefono = models.CharField(max_length=50, null=True)
    clave_requerimiento = models.CharField(max_length=50, null=True)
    cliente_proveedor = models.CharField(max_length=100, null=True)
    rfc_proveedor = models.CharField(max_length=100, null=True)
    Tolva = models.CharField(max_length=50, null=True)
    monto = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    fecha_orden_salida = models.DateField(null=True)
    regresa = models.BooleanField(null=True)
    cargo = models.BooleanField(null=True)
    fecha_regreso = models.DateField(null=True)
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    estatus = models.ForeignKey(EstatusOrdenSalida, on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    usuario_creacion = models.CharField(max_length=20)
    Comentarios = models.CharField(max_length=500,null=True)
    id_plantadestino = models.IntegerField(null=True)


class DetalleOrdenSalida(models.Model):
    orden = models.ForeignKey(EncabezadoOrdenSalida, on_delete=models.PROTECT, null=True)
    folio = models.CharField(max_length=50, null=True)
    partida = models.IntegerField(null=True)
    descripcion = models.CharField(max_length=255, null=True)
    cantidad = models.IntegerField(null=True)  # Captura
    unidad_medida = models.CharField(max_length=50, null=True)
    orden_compra = models.CharField(max_length=50, null=True)  # Captura
    producto = models.CharField(max_length=100, null=True)  # Captura
    Costo_Material = models.DecimalField(max_digits=18, decimal_places=2, null=True)  # Captura
    Retorno = models.CharField(max_length=1, null=True)
    fecha_retorno = models.DateField(null=True)

class OrdenesDetalleFlujoAprobacion(models.Model):
    folio = models.CharField(max_length=50)
    orden = models.ForeignKey(EncabezadoOrdenSalida, on_delete=models.PROTECT)
    perfil_aprobador = models.ForeignKey(Perfil, on_delete=models.PROTECT)
    aprobador = models.ForeignKey(CustomUser1, on_delete=models.PROTECT)
    aprobado = models.IntegerField()  # 0 - Rechazado. 1 - Aprobado, 2 - Pendiente
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    id_flujo = models.IntegerField(null=True)
    fecha_estatus = models.DateTimeField(null=True)  # Añade esta línea para la nueva columna

class FechasRetorno(models.Model):
    folio = models.IntegerField(null=True)
    fecha = models.DateField(null=True)
    usuario = models.CharField(max_length=50, null=True)
    fecha_retorno = models.DateField(null=True)
    id_orden = models.ForeignKey(EncabezadoOrdenSalida, on_delete=models.PROTECT, null=True)

class FirmasOrdenSalida(models.Model):
    folio = models.IntegerField(null=True)
    nombre_solicitante = models.CharField(max_length=100, null=True)
    nombre_autorizador = models.CharField(max_length=100, null=True)
    departamento = models.CharField(max_length=50, null=True)
    id_orden = models.ForeignKey(EncabezadoOrdenSalida, on_delete=models.PROTECT, null=True)

class CategoriaAdjunto(models.Model):
    categoria = models.CharField(max_length=60, null=True, blank=True)

class MotivosAdjunto(models.Model):
    motivo = models.CharField(max_length=100, null=True, blank=True)
    activo = models.BooleanField(default=True)
    area = models.CharField(max_length=100, null=True, blank=True)

class Motivos(models.Model):
    motivo = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        ordering = ['motivo']
        

def adjunto_file_path(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    # return os.path.join(folio, 'Vigilancia', filename)
    return os.path.join('OrdenesFiles', folio, 'Vigilancia', filename)


# Agregue esto CA
def adjunto_file_path_orden(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    # return os.path.join(folio, 'Orden', filename)
    return os.path.join('OrdenesFiles', folio, 'Orden', filename)


def adjunto_file_path_rechazada(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    # return os.path.join(folio, 'Rechazada', filename)
    return os.path.join('OrdenesFiles', folio, 'Rechazada', filename)


def adjunto_file_path_cerrada(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    # return os.path.join(folio, 'Cerrada', filename)
    return os.path.join('OrdenesFiles', folio, 'Cerrada', filename)


def adjunto_file_path_codigo_qr(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    # return os.path.join(folio, 'Cerrada', filename)
    return os.path.join('OrdenesFiles', folio, 'Codigo_qr', filename)


class AdjuntosOrdenes(models.Model):
    folio = models.CharField(max_length=60,null=True)
    id_motivo = models.ForeignKey(MotivosAdjunto, on_delete=models.PROTECT, null=True)
    id_categoria = models.IntegerField(null=True)
    archivo_vigilancia = models.FileField(upload_to=adjunto_file_path, null=True)
    archivo_orden = models.FileField(upload_to=adjunto_file_path_orden, null=True)
    archivo_rechazada = models.FileField(upload_to=adjunto_file_path_rechazada, null=True)
    archivo_cerrada = models.FileField(upload_to=adjunto_file_path_cerrada, null=True)
    archivo_codigo_qr = models.FileField(upload_to=adjunto_file_path_codigo_qr, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(CustomUser1, on_delete=models.SET_NULL, null=True, blank=True, related_name='file_created')
    deleted_at = models.DateTimeField(blank=True, null=True)
    deleted_by = models.ForeignKey(CustomUser1, on_delete=models.SET_NULL, null=True, blank=True, related_name='file_deleted')
    updated_at = models.DateTimeField(blank=True, null=True)
    updated_by = models.ForeignKey(CustomUser1, on_delete=models.SET_NULL, null=True, blank=True, related_name='file_updated')

    def save(self, *args, **kwargs):
        super(AdjuntosOrdenes, self).save(*args,**kwargs)

class MaterialRestanteRetorno(models.Model):
    folio = models.CharField(max_length=50, null=True)
    partida = models.IntegerField(null=True)
    cantidad = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    producto = models.CharField(max_length=100, null=True)
    descripcion = models.CharField(max_length=255, null=True)
    unidad_medida = models.CharField(max_length=50, null=True)
    orden_compra = models.CharField(max_length=50, null=True)
    id_orden = models.ForeignKey(EncabezadoOrdenSalida, on_delete=models.PROTECT, null=True)

class OrdenPlanta(models.Model):
    id_planta = models.IntegerField()
    id_tipoorden = models.IntegerField()


# NUEVOS CATALOGOS SOLICITADOS POR ROCIO

class Proveedor(models.Model):
    razon_social = models.CharField(max_length=100)
    rfc_proveedor = models.CharField(max_length=13)
    telefono = models.CharField(max_length=15)
    direccion = models.CharField(max_length=200)
    ciudad = models.CharField(max_length=50)
    estado = models.CharField(max_length=50)
    pais = models.CharField(max_length=50)
    codigo_postal = models.CharField(max_length=50, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['razon_social']

class Transportista(models.Model):
    razon_social = models.CharField(max_length=100)
    rfc = models.CharField(max_length=13)
    telefono = models.CharField(max_length=15)
    direccion = models.CharField(max_length=200)
    ciudad = models.CharField(max_length=50)
    estado = models.CharField(max_length=50)
    pais = models.CharField(max_length=50)
    codigo_postal = models.CharField(max_length=50, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['razon_social']
class SelloManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)

class Sello(models.Model):
    sello = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    objects = SelloManager()


class ClaveRequerimiento(models.Model):
    Nombre = models.CharField(max_length=150)
    SubTipoOrden = models.ForeignKey(SubTipoOrden, on_delete=models.PROTECT, null=True)
    activo = models.BooleanField(default=True)

class ImagenesAplicativo(models.Model):
    typeImg = models.CharField(max_length=150)
    requerido = models.BooleanField(default=True)

class VistaConteoOrdenes(models.Model):
    planta_id = models.IntegerField(primary_key=True)
    estatus_id = models.IntegerField()
    usuario_creacion = models.IntegerField()
    cantidad = models.IntegerField()
    fecha_creacion = models.DateTimeField()  # Añadir este campo para reflejar la vista modificada

    class Meta:
        managed = False  # Indica a Django que este modelo no es administrado por la migración de la base de datos
        db_table = 'VistaConteoOrdenes'  # Nombre de la vista en la base de datos


class Log_Orden(models.Model):
    folio = models.CharField(max_length=50)
    usuario = models.TextField(max_length=50)
    descripcion = models.TextField()
    estatus = models.IntegerField()
    # adjunto = models.FileField(upload_to='log/adjuntos/', null=True, blank=True)