from django.db import models

# Create your models here.

class TipoMoneda(models.Model):
    nombre = models.CharField(max_length=100)
    simbolo = models.CharField(max_length=10)


class ControlPrecios(models.Model):
    tipo_moneda = models.ForeignKey(TipoMoneda, on_delete=models.CASCADE)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    Activo = models.BooleanField(default=True)
    fecha_actualizacion = models.DateTimeField(auto_now_add=True)