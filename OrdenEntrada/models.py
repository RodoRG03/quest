import os
from django.db import models
from OrdenSalida.models import Proveedor, MotivosAdjunto
from usuario.models import Planta


# Modelos Carlos Almaras
class TransportLine(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    is_active = models.BooleanField(default=True)


class HorarioPlanta(models.Model):
    hora_inicio = models.TimeField(null=True)
    hora_fin = models.TimeField(null=True)
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)


class EstatusOE(models.Model):
    nombre = models.CharField(max_length=40)

class Paqueteria(models.Model):
    Clave = models.CharField(max_length=100)
    Descripcion = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)


class PersonaRecibe(models.Model):
    nombre = models.CharField(max_length=60, blank=True, null=True)
    correo = models.CharField(max_length=100, blank=True, null=True)
    nomina = models.CharField(max_length=20, blank=True, null=True)
    clave_planta = models.CharField(max_length=20, blank=True, null=True)
    create_by = models.CharField(max_length=20, blank=True, null=True)
    is_active = models.BooleanField(default=True)


class Transportista(models.Model):
    PARCIAL = 'P'
    TOTAL = 'T'
    CATEGORIA_CHOICES = [
        (PARCIAL, 'Parcial'),
        (TOTAL, 'Total'),
    ]
    nombre = models.CharField(max_length=60, blank=True, null=True)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    tipo_entrega = models.CharField(max_length=2, choices=CATEGORIA_CHOICES)
    persona_recibe = models.CharField(max_length=100, null=True)
    placas_transporte = models.CharField(max_length=15)
    folio = models.CharField(max_length=50, blank=True, null=True)
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    create_by = models.CharField(max_length=20, blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True, null=True)
    is_active = models.BooleanField(default=True)
    updated_by = models.CharField(max_length=20, blank=True, null=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True, null=True)
    fuera_de_horario = models.BooleanField(default=False)
    folio_orden_salida = models.CharField(max_length=50, null=True, blank=True)
    estatus = models.IntegerField(null=True) # Aceptada, Pendiente, Rechazada, Cancelado, En Proceso
    paqueteria = models.IntegerField(null=True)
    no_guia = models.CharField(max_length=60, null=True, blank=True)



class OrdenEntrada(models.Model):
    folio = models.CharField(max_length=50)
    folio_orden_salida = models.CharField(max_length=50, blank=True, null=True)
    descripcion = models.TextField()
    unidad_medida = models.CharField(max_length=30)
    cantidad = models.IntegerField()
    create_by = models.CharField(max_length=20)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    updated_by = models.CharField(max_length=20, null=True, blank=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)


class TipoArchivoOrdenes(models.Model):
    nombre = models.CharField(max_length=40)
    is_active = models.BooleanField(default=True)
    is_required = models.BooleanField(default=False)

def adjunto_orden_entrada(instance, filename):
    # Construye la ruta del archivo
    Folio = instance.folio
    tipo_file = instance.tipo.motivo
    return os.path.join('OrdenEntradas', Folio, tipo_file, filename)


class ArchivoOrden(models.Model):
    folio = models.CharField(max_length=25, blank=True, null=True)
    archivo = models.FileField(upload_to=adjunto_orden_entrada)
    tipo = models.ForeignKey(MotivosAdjunto, on_delete=models.PROTECT)
    fecha_subida = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        super(ArchivoOrden, self).save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Guardar la ruta del archivo antes de eliminar la instancia
        if self.archivo:
            if os.path.isfile(self.archivo.path):
                os.remove(self.archivo.path)
        # Llamar al método delete original
        super(ArchivoOrden, self).delete(*args, **kwargs)

# MODELOS DANIEL VILLARREAL GONZALEZ

class Documentacion(models.Model):
    documento = models.CharField(max_length=50, null=True)
    is_active = models.BooleanField(default=True)

# Documentacion y archivos por si el usuario selecciona tipo factura

def adjunto_Factura(instance, filename):
    # Construye la ruta del archivo
    Folio = instance.Folio
    # return os.path.join('OrdenEntradas', Folio, 'Factura', filename)
    return os.path.join('OrdenEntradas', Folio, 'Factura', filename)


class AdjuntosFactura(models.Model):
    Folio = models.CharField(max_length=60,null=True) #folio de la orden de la entrada
    Factura = models.CharField(max_length=50, null=False)
    # Orden_Compra = models.CharField(max_length=50, null=True)
    Documento_Factura = models.FileField(upload_to=adjunto_Factura, null=True)
    Documento_Acuse = models.FileField(upload_to=adjunto_Factura, null=True)
    Documento_Orden_Compra = models.FileField(upload_to=adjunto_Factura, null=True)


    def save(self, *args, **kwargs):
        super(AdjuntosFactura, self).save(*args, **kwargs)


# Documentacion y archivos por si el usuario selecciona tipo Remision

def adjunto_Remision(instance, filename):
    # Construye la ruta del archivo
    Folio = instance.Folio
    return os.path.join('OrdenEntradas', Folio, 'Remision', filename)


class AdjuntosRemision(models.Model):
    Folio = models.CharField(max_length=60,null=True) #folio de la orden de la entrada
    Remision = models.CharField(max_length=50, null=False)
    Orden_Compra = models.CharField(max_length=50, null=False)
    Documento_Remision = models.FileField(upload_to=adjunto_Remision, null=True)
    Documento_Orden_Compra = models.FileField(upload_to=adjunto_Remision, null=True)

    def save(self, *args, **kwargs):
        super(AdjuntosRemision, self).save(*args, **kwargs)

# Documentacion y archivos por si el usuario selecciona tipo Paqueteria

def adjunto_Paqueteria(instance, filename):
    # Construye la ruta del archivo
    Folio = instance.Folio
    # return os.path.join(Folio, 'Paqueteria', filename)
    return os.path.join('OrdenEntradas', Folio, 'Paqueteria', filename)


class AdjuntosPaqueteria(models.Model):
    Folio = models.CharField(max_length=60,null=True) #folio de la orden de la entrada
    Pedimento = models.CharField(max_length=50, null=False)
    Documento_Guia = models.FileField(upload_to=adjunto_Paqueteria, null=True)
    Documento_Pedimento = models.FileField(upload_to=adjunto_Paqueteria, null=True)
    Documento_Carta_Porte = models.FileField(upload_to=adjunto_Paqueteria, null=True)


    def save(self, *args, **kwargs):
        super(AdjuntosPaqueteria, self).save(*args, **kwargs)


# Documentacion y archivos por si el usuario selecciona tipo Retorno Material

def adjunto_Retorno_Material(instance, filename):
    # Construye la ruta del archivo
    Folio = instance.Folio
    # return os.path.join(Folio, 'Retorno_Material', filename)
    return os.path.join('OrdenEntradas', Folio, 'Retorno_Material', filename)


class AdjuntosRetornoMaterial(models.Model):
    Folio = models.CharField(max_length=60,null=True) #folio de la orden de la entrada
    Orden_Salida = models.CharField(max_length=50, null=False)
    Documento_Salida = models.FileField(upload_to=adjunto_Retorno_Material, null=True)
    Documento_Orden_compra = models.FileField(upload_to=adjunto_Retorno_Material, null=True)
    Documento_Remision = models.FileField(upload_to=adjunto_Retorno_Material, null=True)

    def save(self, *args, **kwargs):
        super(AdjuntosRetornoMaterial, self).save(*args, **kwargs)


# CATALOGO PAQUETERIA


