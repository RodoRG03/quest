
from rest_framework import serializers
from .models import TipoMoneda, ControlPrecios


class TipoMonedaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoMoneda
        fields = ['id', 'nombre', 'simbolo']

class ControlPreciosSerializer(serializers.ModelSerializer):
    class Meta:
        model = ControlPrecios
        fields = '__all__'