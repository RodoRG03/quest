from django.db.models import Max
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from utils.responses import Responses
from .models import TipoMoneda, ControlPrecios
from .serializers import TipoMonedaSerializer, ControlPreciosSerializer
from django.shortcuts import get_object_or_404

class TipoMonedaList(APIView):
    def get(self, request):
        tipos_moneda = TipoMoneda.objects.all()
        serializer = TipoMonedaSerializer(tipos_moneda, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = TipoMonedaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.success(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class TipoMonedaDetail(APIView):
    def get_object(self, pk):
        return get_object_or_404(TipoMoneda, pk=pk)

    def get(self, request, pk):
        tipo_moneda = self.get_object(pk)
        serializer = TipoMonedaSerializer(tipo_moneda)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        tipo_moneda = self.get_object(pk)
        serializer = TipoMonedaSerializer(tipo_moneda, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        tipo_moneda = self.get_object(pk)
        tipo_moneda.delete()
        return Responses.success(status=status.HTTP_204_NO_CONTENT)


class ControlPreciosListView(APIView):
    def get(self, request):
        subquery = ControlPrecios.objects.values('tipo_moneda').annotate(max_fecha_actualizacion=Max('fecha_actualizacion'))
        precios = ControlPrecios.objects.filter(fecha_actualizacion__in=subquery.values('max_fecha_actualizacion'))
        serializer = ControlPreciosSerializer(precios, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ControlPreciosSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class ControlPreciosDetailView(APIView):
    def get(self, request, pk):
        precio = get_object_or_404(ControlPrecios, pk=pk)
        serializer = ControlPreciosSerializer(precio)
        return Response(serializer.data)

    def put(self, request, pk):
        precio = get_object_or_404(ControlPrecios, pk=pk)
        serializer = ControlPreciosSerializer(precio, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        precio = get_object_or_404(ControlPrecios, pk=pk)
        precio.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)