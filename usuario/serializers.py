from rest_framework import serializers
from .models import Perfil, PerfilUsuario, Planta, Modulos, ModulosPerfil, PlantasUsuario, CustomUser1



class PerfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = Perfil
        fields = '__all__'


class Usuario1Serializer(serializers.ModelSerializer):
    perfil_nombre = serializers.CharField(source='perfil.nombre', read_only=True)

    class Meta:
        model = CustomUser1
        fields = ['id', 'name', 'perfil', 'perfil_nombre', 'NoNomina', 'is_active', 'email', 'FechaAdd', 'FechaUpd']

class PerfilUsuarioSerializer(serializers.ModelSerializer):
    perfil = PerfilSerializer()
    class Meta:
        model = PerfilUsuario
        fields = ['no_nomina', 'perfil', 'clave_planta', 'activo']

class PlantaSerializer(serializers.ModelSerializer):
    ClavePlanta = serializers.StringRelatedField(source='ClavePlanta.ClavePlanta')
    Planta = serializers.StringRelatedField(source='ClavePlanta.Planta')
    is_active = serializers.StringRelatedField(source='ClavePlanta.is_active')
    id_planta = serializers.StringRelatedField(source='ClavePlanta.id')

    class Meta:
        model = PlantasUsuario
        fields = ['id', 'NoNomina', 'ClavePlanta', 'Planta', 'is_active','aprobador', 'id_planta']

class PlantaSerializer2(serializers.ModelSerializer):

    class Meta:
        model = Planta
        fields = '__all__'


class ModuloLoginSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Hacer modificaciones en 'data' según necesites
        data['modulo'] = Modulos.objects.get(id=data['id_modulo']).nombre
        return data
    class Meta:
        model = ModulosPerfil
        fields = ['id_modulo']
        #fields = '__all__'
        depth: 1


class ModulosPerfilSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)

        # ModulosPerfil, Modulos

        # Hacer modificaciones en 'data' según necesites
        data['modulo'] = Modulos.objects.get(id=data['id_modulo']).nombre
        return data
    class Meta:
        model = ModulosPerfil
        fields = ['id_modulo','activo']
        #fields = ['id_modulo', 'activo']
        depth: 1


class PlantasUsuarioSerializer(serializers.ModelSerializer):
    NoNomina = serializers.StringRelatedField(source='NoNomina.NoNomina')
    ClavePlanta = serializers.StringRelatedField(source='ClavePlanta.ClavePlanta')

    class Meta:
        model = PlantasUsuario
        fields = ['NoNomina', 'ClavePlanta', 'aprobador']



class AreaSerializer(serializers.Serializer):
    ClaveArea = serializers.CharField(max_length=255)  # Usa CharField si ClaveArea puede no ser un entero
    Area = serializers.CharField(max_length=255)


class UpdatePerfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser1
        fields = ['perfil']