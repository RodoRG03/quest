from django.db import models

class Perfil(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
#

class CustomUser1(models.Model):
    name = models.CharField(max_length=100)
    perfil = models.ForeignKey(Perfil, on_delete=models.PROTECT)
    NoNomina = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    email = models.CharField(max_length=100)
    FechaAdd = models.DateTimeField(auto_now_add=True)
    FechaUpd = models.DateTimeField(auto_now_add=True)


class PerfilUsuario(models.Model):
    no_nomina = models.CharField(max_length=20, blank=False)
    perfil = models.ForeignKey(Perfil, on_delete=models.PROTECT)
    clave_planta = models.CharField(max_length=20, blank=False)
    activo = models.BooleanField(default=True)

# ***
class PlantaManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)

class Planta(models.Model):
    ClavePlanta = models.CharField(max_length=100)
    Planta = models.TextField()
    is_active = models.BooleanField(default=True)

    objects = PlantaManager()

    class Meta:
        ordering = ['Planta']
# **


class PlantasUsuario(models.Model):
    NoNomina = models.CharField(max_length=20, blank=False)
    ClavePlanta = models.ForeignKey(Planta, on_delete=models.PROTECT)
    aprobador = models.BooleanField(default=False)
    id_perfil = models.IntegerField(null=True)
    is_active = models.BooleanField(default=True)

#MODELOS PARA VALIDAR LOS MODULOS POR PERFIL

class Modulos(models.Model):
    nombre = models.CharField(max_length=20)

class ModulosPerfil(models.Model):
    id_perfil = models.BigIntegerField()
    id_modulo = models.BigIntegerField()
    activo = models.BooleanField(default=True)