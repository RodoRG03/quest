from django.db import models
from OrdenSalida.models import TipoOrden
from usuario.models import Perfil, Planta, CustomUser1
from OrdenEntrada.models import Transportista


# Create your models here.
class FlujoAprobacion(models.Model):
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    tipo_orden = models.ForeignKey(TipoOrden, on_delete=models.PROTECT)
    perfil = models.ForeignKey(Perfil, on_delete=models.PROTECT)
    nivel_aprobacion = models.IntegerField(default=1)
    activo = models.BooleanField()
    monto = models.IntegerField(default=0, null=True)
    clave_requerimiento = models.CharField(max_length=70, blank=True, null=True)

# Ordenes de aprobacion par las ordenes de entrada

class FlujoAprobacionOE(models.Model):
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    perfil = models.ForeignKey(Perfil, on_delete=models.PROTECT)
    nivel_aprobacion = models.IntegerField(default=1)
    horario = models.IntegerField(default=0, null=True)
    is_active = models.BooleanField()


class OrdenesDetalleFlujoAprobacionOE(models.Model):
    folio = models.CharField(max_length=50) #Se enviara el Folio que tien een el local storage
    perfil_aprobador = models.ForeignKey(Perfil, on_delete=models.PROTECT) # Inserta el perfil segun FlujoAprobacionOE
    aprobador = models.ForeignKey(CustomUser1, on_delete=models.PROTECT) # id de la tabla CustomUser1
    aprobado = models.IntegerField()  # 0 - Rechazado. # 1 - Aprobado, # 2 - Pendiente
    planta = models.ForeignKey(Planta, on_delete=models.PROTECT) #id planta
    fecha_estatus = models.DateTimeField(null=True)  # se agrega la fecha en que se aprobo