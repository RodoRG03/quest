import mimetypes
import cx_Oracle
import os
from datetime import timedelta
from django.db.models import Q
from django.http import Http404, FileResponse
from django.utils import timezone
from django.utils.datetime_safe import datetime
from django.utils.timezone import make_aware
from rest_framework import status
from rest_framework.views import APIView
from OSQuestum import settings
from OrdenEntrada.models import TransportLine, HorarioPlanta, Documentacion, AdjuntosFactura, \
    AdjuntosRemision, AdjuntosPaqueteria, AdjuntosRetornoMaterial, Paqueteria, Transportista, OrdenEntrada, \
    TipoArchivoOrdenes, ArchivoOrden, EstatusOE, PersonaRecibe
from OrdenEntrada.serializers import TransportLineSerializer, HorarioPlantaSerializer, \
    DocumentacionSerializer, AdjuntosFacturaSerializer, AdjuntosRemisionSerializer, AdjuntosPaqueteriaSerializer, \
    AdjuntosRetornoMaterialSerializer, PaqueteriaSerializer, TransportistaSerializer, OrdenEntradaSerializer, \
    TipoArchivoOrdenesSerializer, ArchivoOrdenSerializer, PersonaRecibeSerializer
from OrdenSalida.models import EncabezadoOrdenSalida
from usuario.models import Planta, PlantasUsuario, CustomUser1
from utils.responses import Responses

# Create your views here.
# Transportes
class TransportLineList(APIView):

    def get(self, request):
        try:
            transporte = TransportLine.objects.all().order_by('id')
            serializer = TransportLineSerializer(transporte, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'nombre' not in request.data:
                return Responses.error(data={'message': 'El campo nombre es requerido.'})
            if 'descripcion' not in request.data:
                return Responses.error(data={'message': 'El campo descripcion es requerido.'})

            nombre = request.data.get('nombre')
            descripcion = request.data.get('descripcion')
            is_active = request.data.get('is_active')
            transporte = TransportLine.objects.create(nombre=nombre, descripcion=descripcion, is_active=is_active)

            serializer = TransportLineSerializer(transporte)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class TransportLineDetail(APIView):

    def get_object(self, pk):
        try:
            return TransportLine.objects.get(pk=pk)
        except TransportLine.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El perfil proporcionado no existe.'})

    def get(self, request, pk):
        transporte = self.get_object(pk)
        serializer = TransportLineSerializer(transporte)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            transporte = self.get_object(pk)

            nombre = request.data.get('nombre')
            descripcion = request.data.get('descripcion')

            transporte.nombre = nombre
            transporte.descripcion = descripcion
            transporte.save()

            serializer = TransportLineSerializer(transporte)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        transporte = self.get_object(pk)
        transporte.delete()
        return Responses.deleted(status=204)


# Horario
class HorariosByPlanta(APIView):

    def get(self, request):
        try:
            planta = request.query_params.get('planta')
            serializer = None
            if planta is not None:
                horario = HorarioPlanta.objects.filter(planta_id=planta).order_by('id')
                serializer = HorarioPlantaSerializer(horario, many=True)
            else:
                horario = HorarioPlanta.objects.filter().order_by('id')
                serializer = HorarioPlantaSerializer(horario, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class HorarioPlantaList(APIView):

    def get(self, request):
        try:
            planta = request.query_params.get('planta')
            clave_planta = request.query_params.get('clave_planta')
            serializer = None
            if planta is not None:
                horario = HorarioPlanta.objects.filter(is_active=True, planta_id=planta).order_by('id')
                serializer = HorarioPlantaSerializer(horario, many=True)
            elif clave_planta is not None:
                horario = HorarioPlanta.objects.filter(is_active=True, planta__ClavePlanta=clave_planta).order_by('id')
                serializer = HorarioPlantaSerializer(horario, many=True)
            else:
                horario = HorarioPlanta.objects.filter(is_active=True).order_by('id')
                serializer = HorarioPlantaSerializer(horario, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'hora_inicio' not in request.data:
                return Responses.error(data={'message': 'El campo hora_inicio es requerido.'})
            if 'hora_fin' not in request.data:
                return Responses.error(data={'message': 'El campo hora_fin es requerido.'})
            if 'planta' not in request.data:
                return Responses.error(data={'message': 'El campo planta es requerido.'})

            hora_inicio = request.data.get('hora_inicio')
            hora_fin = request.data.get('hora_fin')
            planta_id = request.data.get('planta')

            if HorarioPlanta.objects.filter(planta_id=planta_id, is_active=True):
                return Responses.error(data={'message': 'Ya existe una planta con horario.'})

            horario = HorarioPlanta.objects.create(hora_inicio=hora_inicio,
                                                hora_fin=hora_fin,
                                                planta_id=planta_id)

            serializer = HorarioPlantaSerializer(horario)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class HorarioPlantaDetail(APIView):

    def get_object(self, pk):
        try:
            return HorarioPlanta.objects.get(pk=pk, is_active=True)
        except HorarioPlanta.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def get(self, request, pk):
        horario = self.get_object(pk)
        serializer = HorarioPlantaSerializer(horario)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            horario = self.get_object(pk)

            hora_inicio = request.data.get('hora_inicio')
            hora_fin = request.data.get('hora_fin')
            planta = request.data.get('planta')
            planta_obj = Planta.objects.get(id=planta)

            horario.hora_inicio = hora_inicio
            horario.hora_fin = hora_fin
            horario.planta = planta_obj
            horario.save()

            serializer = HorarioPlantaSerializer(horario)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        horario = self.get_object(pk)
        horario.is_active = False
        horario.save()
        return Responses.deleted(status=204)


class PersonaRecibeList(APIView):
    # GET (Listar todas las instancias)
    def get(self, request):
        id_planta = request.query_params.get('ClavePlanta')
        nomina = request.query_params.get('NoNomina')

        # Inicializar clave_planta como None
        clave_planta = None

        # Obtener clave_planta si se proporciona id_planta
        if id_planta:
            try:
                clave_planta = Planta.objects.get(id=id_planta).ClavePlanta
            except Planta.DoesNotExist:
                return Responses.success(
                    data='',
                    message='Planta no encontrada',
                    status=status.HTTP_200_OK
                )

        # Construir filtro dinámico
        filters = Q()
        if nomina:
            filters &= Q(nomina__icontains=nomina) | Q(nombre__icontains=nomina)
        if clave_planta:
            filters &= Q(clave_planta__icontains=clave_planta)

        # Aplicar los filtros y buscar los registros
        personas = PersonaRecibe.objects.filter(filters)

        # Verificar si existen registros
        if not personas.exists():
            return Responses.success(
                data='',
                message='No se encontró ningún usuario registrado',
                status=status.HTTP_200_OK
            )

        # Serializar y devolver datos
        serializer = PersonaRecibeSerializer(personas, many=True)
        return Responses.success(data=serializer.data)


    # POST (Crear una nueva instancia)
    def post(self, request):
        try:
            nomina = request.data.get('nomina')
            if PersonaRecibe.objects.filter(nomina=nomina, is_active=True).exists():
                return Responses.error(data={'msg': 'Usuario ya registrado.'})
            if PersonaRecibe.objects.filter(nomina=nomina, is_active=False).exists():
                persona = PersonaRecibe.objects.get(nomina=nomina, is_active=False)
                persona.is_active = True
                persona.save()
                return Responses.success()
            else:
                serializer = PersonaRecibeSerializer(data=request.data)
                if serializer.is_valid():
                    serializer.save()
                    return Responses.success(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})



class PersonaRecibeDetail(APIView):

    def get_object(self, pk):
        try:
            return PersonaRecibe.objects.get(pk=pk, is_active=True)
        except PersonaRecibe.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def get(self, request, pk):
        persona = self.get_object(pk)
        serializer = PersonaRecibeSerializer(persona)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            persona = self.get_object(pk)

            nombre = request.data.get('nombre')
            correo = request.data.get('correo')
            nomina = request.data.get('nomina')
            clave_planta = request.data.get('clave_planta')
            is_active = request.data.get('is_active')

            persona.nombre = nombre
            persona.correo = correo
            persona.nomina = nomina
            persona.clave_planta = clave_planta
            persona.is_active = is_active
            persona.save()

            serializer = PersonaRecibeSerializer(persona)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        persona = self.get_object(pk)
        persona.is_active = False
        persona.save()
        return Responses.deleted(status=204)


# Transportista
class TransportistaList(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio')
            transporte = None
            serializer = None

            if folio is not None:
                transporte = Transportista.objects.filter(is_active=True, folio=folio).order_by('id')
                serializer = TransportistaSerializer(transporte, many=True)
            else:
                transporte = Transportista.objects.all().order_by('id')
                serializer = TransportistaSerializer(transporte, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request, *args, **kwargs):
        try:
            folio = request.data.get('folio')
            # Validar que los campos requeridos estén en el request
            required_fields = ['nombre', 'proveedor', 'tipo_entrega',
                               'persona_recibe', 'placas_transporte', 'planta', 'create_by', 'is_active', 'paqueteria']

            missing_fields = [field for field in required_fields if field not in request.data]
            if missing_fields:
                return Responses.error(
                    {'message': f'Los siguientes campos son requeridos: {", ".join(missing_fields)}'},
                    status=400
                )

            if folio is not None:
                if not Transportista.objects.filter(folio=folio).exists():
                    return Responses.error(data={'message': 'El folio proporcionado no existe.'})

                transporte = Transportista.objects.get(folio=folio)

                nombre = request.data.get('nombre')
                linea_transporte = request.data.get('linea_transporte')
                proveedor = request.data.get('proveedor')
                tipo_entrega = request.data.get('tipo_entrega')
                persona_recibe = request.data.get('persona_recibe')
                placas_transporte = request.data.get('placas_transporte')
                planta = request.data.get('planta')
                is_active = request.data.get('is_active')
                updated_by = request.data.get('updated_by')
                folio_orden_salida = request.data.get('folio_orden_salida')
                paqueteria = request.data.get('paqueteria')
                no_guia = request.data.get('no_guia')

                transporte.nombre = nombre
                transporte.proveedor.id = proveedor
                transporte.tipo_entrega = tipo_entrega
                transporte.persona_recibe = persona_recibe
                transporte.placas_transporte = placas_transporte
                transporte.planta.id = planta
                transporte.is_active = is_active
                transporte.updated_by = updated_by
                transporte.folio_orden_salida = folio_orden_salida
                transporte.paqueteria = paqueteria
                transporte.no_guia = no_guia
                transporte.save()

                serializer = TransportistaSerializer(transporte)

                return Responses.updated(data=serializer.data)

            else:
                planta = request.data.get('planta')
                if not HorarioPlanta.objects.filter(planta_id=planta, is_active=True).exists():

                    planta_horario = HorarioPlanta.objects.create(hora_inicio='08:00:00',
                                                                  hora_fin='20:00:00',
                                                                  planta_id=planta,
                                                                  is_active=True)

                # Validar y serializar los datos
                serializer = TransportistaSerializer(data=request.data)
                if serializer.is_valid():
                    # Obtener datos validados
                    planta = serializer.validated_data['planta']
                    fecha_creacion = datetime.now()

                    # Validar si la entrada está dentro de horario permitido
                    fuera_de_horario = not self.esta_en_horario(planta, fecha_creacion)
                    serializer.validated_data['fuera_de_horario'] = fuera_de_horario

                    # Generar el folio
                    folio = self.generar_folio(planta, fecha_creacion)
                    serializer.validated_data['folio'] = folio
                    serializer.validated_data['estatus'] = 5

                    # Crear el transportista con los datos validados
                    transportista = serializer.save()

                    # cambiar estatus de orden salida


                    return Responses.success(data=serializer.data, status=201)
                else:
                    return Responses.error(serializer.errors, status=400)

        except Exception as e:
            print(e)
            return Responses.error({'msg': 'Error en el servicio', 'ex': str(e)}, status=500)

    def esta_en_horario(self, planta, fecha_creacion):
        horarios = HorarioPlanta.objects.filter(planta=planta)

        # Verificar si la hora de entrada está dentro de algún horario
        for horario in horarios:
            if horario.hora_inicio <= fecha_creacion.time() <= horario.hora_fin:
                return True
        return False

    def generar_folio(self, planta, fecha_creacion):
        # Formato del folio: planta+año+mes+consecutivo
        year = fecha_creacion.strftime("%Y")
        mes = fecha_creacion.strftime("%m")

        # Contar las órdenes del mismo mes y planta para generar el consecutivo
        contador = Transportista.objects.filter(planta=planta, fecha_creacion__year=year,
                                                fecha_creacion__month=mes).count()

        consecutivo = f"{contador + 1}"  # Formato de 4 dígitos

        return f"{planta.ClavePlanta}-{year}-{mes}-{consecutivo}"


class TransportistaDetail(APIView):

    def get_object(self, pk):
        try:
            return Transportista.objects.get(pk=pk)
        except Transportista.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def get(self, request, pk):
        transporte = self.get_object(pk)
        serializer = TransportistaSerializer(transporte)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            transporte = self.get_object(pk)

            nombre = request.data.get('nombre')
            linea_transporte = request.data.get('linea_transporte')
            proveedor = request.data.get('proveedor')
            tipo_entrega = request.data.get('tipo_entrega')
            persona_recibe = request.data.get('persona_recibe')
            placas_transporte = request.data.get('placas_transporte')
            planta = request.data.get('planta')
            is_active = request.data.get('is_active')
            updated_by = request.data.get('updated_by')


            tiempo_actual = timezone.now()
            if tiempo_actual >= transporte.fecha_creacion + timedelta(hours=24):
                return Responses.error(data={'message': 'Ya han pasado 24 horas.'})

            transporte.nombre = nombre
            transporte.linea_transporte.id = linea_transporte
            transporte.proveedor.id = proveedor
            transporte.tipo_entrega = tipo_entrega
            transporte.persona_recibe = persona_recibe
            transporte.placas_transporte = placas_transporte
            transporte.planta.id = planta
            transporte.is_active = is_active
            transporte.updated_by = updated_by

            transporte.save()

            serializer = TransportistaSerializer(transporte)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        transporte = self.get_object(pk)
        transporte.delete()
        return Responses.deleted(status=204)


class TransportistaCancelar(APIView):

    def post(self, request):
        try:
            folio = request.query_params.get('folio')

            # cancelar estatus orden
            get_orden = Transportista.objects.filter(folio=folio)
            get_orden.update(estatus=4)

            return Responses.success()
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


# Tipos de archivo ordenes
class TipoArchivoOrdenesList(APIView):

    def get(self, request):
        try:
            tipo_archivo = TipoArchivoOrdenes.objects.filter(is_active=True).order_by('id')
            serializer = TipoArchivoOrdenesSerializer(tipo_archivo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'nombre' not in request.data:
                return Responses.error(data={'message': 'El campo nombre es requerido.'})

            nombre = request.data.get('nombre')

            tipo_archivo = TipoArchivoOrdenes.objects.create(
                nombre=nombre
            )

            serializer = TipoArchivoOrdenesSerializer(tipo_archivo)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class TipoArchivoOrdenesDetail(APIView):

    def get_object(self, pk):
        try:
            return TipoArchivoOrdenes.objects.get(pk=pk, is_active=True)
        except TipoArchivoOrdenes.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def get(self, request, pk):
        tipo_archivo = self.get_object(pk)
        serializer = TipoArchivoOrdenesSerializer(tipo_archivo)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            tipo_archivo = self.get_object(pk)
            nombre = request.data.get('nombre')

            tipo_archivo.nombre = nombre
            tipo_archivo.save()

            serializer = TipoArchivoOrdenesSerializer(tipo_archivo)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        unidad_medida = self.get_object(pk)
        unidad_medida.is_active = False
        return Responses.deleted(status=204)



# Orden de Entrada
class OrdenEntradaList(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio')
            horario = None
            serializer = None

            if folio is not None:
                orden = OrdenEntrada.objects.filter(is_active=True, folio=folio).order_by('id')
                serializer = OrdenEntradaSerializer(orden, many=True)
            else:
                orden = OrdenEntrada.objects.filter(is_active=True).order_by('id')
                serializer = OrdenEntradaSerializer(orden, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if not isinstance(request.data, list):
                return Responses.error(data={'message': 'Se espera una lista de objetos.'},
                                       status=status.HTTP_400_BAD_REQUEST)

            ordenes_creadas = []
            ordenes_actualiadas = []
            errores = []

            for index, item in enumerate(request.data):
                try:
                    # Validación de campos requeridos para cada objeto
                    if 'folio' not in item:
                        errores.append({'index': index, 'message': 'El campo folio es requerido.'})
                        continue
                    if 'descripcion' not in item:
                        errores.append({'index': index, 'message': 'El campo descripcion es requerido.'})
                        continue
                    if 'unidad_medida' not in item:
                        errores.append({'index': index, 'message': 'El campo unidad_medida es requerido.'})
                        continue
                    if 'cantidad' not in item:
                        errores.append({'index': index, 'message': 'El campo cantidad es requerido.'})
                        continue
                    if 'create_by' not in item:
                        errores.append({'index': index, 'message': 'El campo create_by es requerido.'})
                        continue

                    # Extracción de los campos del objeto
                    id = item.get('id')
                    folio = item.get('folio')
                    descripcion = item.get('descripcion')
                    unidad_medida = item.get('unidad_medida')
                    cantidad = item.get('cantidad')
                    updated_by = item.get('updated_by')
                    create_by = item.get('create_by')
                    # Por defecto 'true'
                    folio_salida = item.get('folio_salida')

                    # Creación de la orden de entrada
                    if id is not None:
                        if OrdenEntrada.objects.filter(id=id).exists():
                            orden_entrada = OrdenEntrada.objects.get(id=id)
                            orden_entrada.descripcion = descripcion
                            orden_entrada.unidad_medida = unidad_medida
                            orden_entrada.cantidad = cantidad
                            orden_entrada.save()
                            ordenes_creadas.append(orden_entrada)
                    else:

                        orden = OrdenEntrada.objects.create(
                            folio=folio,
                            descripcion=descripcion,
                            unidad_medida=unidad_medida,
                            cantidad=cantidad,
                            folio_orden_salida=folio_salida,
                            create_by=create_by
                        )
                        encabezado = Transportista.objects.get(folio=folio)
                        encabezado.estatus = 5
                        encabezado.save()
                        ordenes_creadas.append(orden)

                except Exception as e:
                    errores.append({'index': index, 'message': str(e)})
                    continue

            # Serializar los objetos creados
            if ordenes_creadas:
                serializer = OrdenEntradaSerializer(ordenes_creadas, many=True)
                data = {'created': serializer.data, 'errors': errores}
                return Responses.success(data=data)
            else:
                return Responses.error(
                    data={'message': 'No se pudo crear ninguna orden de entrada.', 'errors': errores},
                    status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': str(e)},
                                   status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class OrdenEntradaDetail(APIView):

    def get_object(self, pk):
        try:
            return OrdenEntrada.objects.get(pk=pk, is_active=True)
        except OrdenEntrada.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def get(self, request, pk):
        orden_entrada = self.get_object(pk)
        serializer = OrdenEntradaSerializer(orden_entrada)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            orden_entrada = self.get_object(pk)

            folio = request.data.get('folio')
            descripcion = request.data.get('descripcion')
            unidad_medida = request.data.get('unidad_medida')
            cantidad = request.data.get('cantidad')
            planta = request.data.get('planta')
            transportista = request.data.get('transportista')
            updated_by = request.data.get('updated_by')
            tiempo_actual = timezone.now()

            if tiempo_actual >= orden_entrada.fecha_creacion + timedelta(hours=24):
                return Responses.error(data={'message': 'Ya han pasado 24 horas.'})

            orden_entrada.folio = folio
            orden_entrada.descripcion = descripcion
            orden_entrada.unidad_medida = unidad_medida
            orden_entrada.cantidad = cantidad
            orden_entrada.planta.id = planta
            orden_entrada.transportista.id = transportista
            orden_entrada.updated_by = updated_by

            orden_entrada.save()
            # Si se envía un archivo nuevo, actualizarlo
            archivo = request.FILES.get('archivo')
            tipo_archivo = request.data.get('tipo_archivo')

            if archivo:
                # Si el archivo ya existe, actualizarlo
                try:
                    archivo_orden = ArchivoOrden.objects.get(orden=orden_entrada)
                    if archivo_orden.archivo:
                        ruta_archivo_anterior = os.path.join(settings.MEDIA_ROOT, archivo_orden.archivo.name)
                        if os.path.exists(ruta_archivo_anterior):
                            os.remove(ruta_archivo_anterior)

                    archivo_orden.archivo = archivo
                    archivo_orden.tipo_id = tipo_archivo if tipo_archivo else archivo_orden.tipo_id
                    archivo_orden.save()
                except ArchivoOrden.DoesNotExist:
                    # Si no existe un archivo previo, crear uno nuevo
                    ArchivoOrden.objects.create(
                        orden=orden_entrada,
                        folio=orden_entrada.folio,
                        archivo=archivo,
                        tipo_id=tipo_archivo
                    )

            serializer = OrdenEntradaSerializer(orden_entrada)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        unidad_medida = self.get_object(pk)
        unidad_medida.is_active = False
        unidad_medida.save()
        return Responses.deleted(status=204)


# ArchivoOrden
class ArchivoOrdenList(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio')
            tipo = request.query_params.get('tipo', None)
            serializer = None

            if folio is not None:
                archivo = ArchivoOrden.objects.filter(is_active=True, folio=folio).order_by('id')

                if tipo:
                    archivo.filter(tipo=tipo)
                serializer = ArchivoOrdenSerializer(archivo, many=True)
            else:
                archivo = ArchivoOrden.objects.filter(is_active=True).order_by('id')
                serializer = ArchivoOrdenSerializer(archivo, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'folio' not in request.data:
                return Responses.error(data={'message': 'El campo folio es requerido.'})
            if 'tipo_archivo' not in request.data:
                return Responses.error(data={'message': 'El campo tipo_archivo es requerido.'})

            folio = request.data.get('folio')

            # data del archivo
            archivo = request.FILES.get('archivo')
            tipo_archivo = request.data.get('tipo_archivo')

            archivo = ArchivoOrden.objects.create(
                folio=folio,
                archivo=archivo,
                tipo_id=tipo_archivo
            )

            serializer = ArchivoOrdenSerializer(archivo)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class ArchivoOrdenDetail(APIView):

    def get_object(self, pk):
        try:
            return ArchivoOrden.objects.get(pk=pk, is_active=True)
        except ArchivoOrden.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El id proporcionado no existe.'})

    def put(self, request, pk):
        archivo_orden = self.get_object(pk)
        if not archivo_orden:
            return Responses.error(status=404, data={'message': 'El archivo no existe.'})

        # Validamos si hay un archivo en la solicitud
        if 'archivo' not in request.FILES:
            return Responses.error(status=400,
                                   data={'message': 'Debes proporcionar un archivo para reemplazar el existente.'})

        # Guardamos el archivo actual antes de reemplazarlo
        archivo_anterior = archivo_orden.archivo.path if archivo_orden.archivo else None

        # Actualizamos el archivo con el nuevo contenido
        archivo_orden.archivo = request.FILES['archivo']
        archivo_orden.save()

        # Eliminamos el archivo anterior si existe
        if archivo_anterior and os.path.isfile(archivo_anterior):
            os.remove(archivo_anterior)

        return Responses.success(data={'message': 'Archivo actualizado correctamente.'})

    def delete(self, request, pk):
        unidad_medida = self.get_object(pk)
        unidad_medida.delete()
        return Responses.deleted(status=204)


class FileView(APIView):
    def get(self, request, *args, **kwargs):
        # Obtener los parámetros de consulta
        folio = request.query_params.get('folio')
        filename = request.query_params.get('filename')
        tipo = request.query_params.get('tipo')

        project_base_directory = settings.BASE_DIR

        # Primera ruta de búsqueda
        file_path = os.path.join(project_base_directory, 'OrdenEntradas', folio, tipo, filename)

        # Verifica si el archivo existe en la primera ruta
        if not os.path.isfile(file_path):
            print(f"Archivo no encontrado en la primera ruta: {file_path}")

            # Si no se encuentra, buscar en la segunda ruta
            file_path = os.path.join(project_base_directory, 'OrdenEntradas', folio, tipo, filename)
            print(f"Buscando en la segunda ruta: {file_path}")

            # Verifica si el archivo existe en la segunda ruta
            if not os.path.isfile(file_path):
                print(f"Archivo no encontrado en la segunda ruta: {file_path}")
                return Responses.error(data={"error": "Archivo no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        # Determinar el tipo MIME del archivo
        mime_type, _ = mimetypes.guess_type(file_path)

        # Devuelve el archivo como una respuesta
        return FileResponse(open(file_path, 'rb'), content_type=mime_type, filename=os.path.basename(file_path))


class FiltrosOrdenes(APIView):
    def get(self, request, NoNomina):
        try:

            # Obtén las plantas asociadas al usuario
            plantas_usuario = PlantasUsuario.objects.filter(NoNomina=NoNomina)
            plantas_ids = plantas_usuario.values_list('ClavePlanta', flat=True)
            perfil = CustomUser1.objects.get(NoNomina=NoNomina)

            # Obtener los parámetros opcionales de estatus y tipo_orden
            estatus = request.query_params.get('Estatus')
            if EstatusOE.objects.filter(id=estatus).exists():
                estatus_id = EstatusOE.objects.get(id=estatus).id
            else:
                estatus_id = None

            fecha_inicio_str = request.query_params.get('fecha_inicio')
            fecha_fin_str = request.query_params.get('fecha_fin')

            # Validar y convertir las fechas si están presentes
            if fecha_inicio_str and fecha_fin_str:
                try:
                    fechai = datetime.strptime(fecha_inicio_str, '%Y-%m-%d %H:%M:%S')
                    fechaf = datetime.strptime(fecha_fin_str, '%Y-%m-%d %H:%M:%S')

                    fecha_inicio = fechai.strftime('%Y-%m-%d')
                    fecha_fin = fechaf.strftime('%Y-%m-%d')

                    # Convertir las fechas a objetos datetime
                    fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                    fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d') + timedelta(days=1) - timedelta(
                        seconds=1)

                    # Hacer las fechas conscientes de la zona horaria si es necesario (por ejemplo, UTC)
                    fecha_inicio = make_aware(fecha_inicio)
                    fecha_fin = make_aware(fecha_fin)
                except ValueError:
                    return Responses.error(message='Formato de fecha inválido. Use YYYY-MM-DD.', status=400)
            else:
                # Si las fechas no están presentes, no incluir filtro de fechas
                fecha_inicio = None
                fecha_fin = None

            # Definir el filtro base
            ordenes = Transportista.objects.all().order_by('-fecha_creacion')

            # Filtros
            planta_id = request.query_params.get('planta')
            responsable_recibir = request.query_params.get('persona_recibe')  # nomina
            factura = request.query_params.get('Factura') # factura
            remision = request.query_params.get('Remision') # remision
            paqueteria = request.query_params.get('Pedimento') # paqueteria
            retorno = request.query_params.get('Retorno')

            # Si las fechas están presentes, aplicar el filtro de rango de fechas
            if fecha_inicio and fecha_fin:
                ordenes = ordenes.filter(fecha_creacion__range=[fecha_inicio, fecha_fin])

            # Filtrado adicional basado en el perfil del usuario
            if perfil.perfil_id in [1, 2, 11]:
                # Filtra todas las órdenes
                if planta_id:
                    ordenes = ordenes.filter(planta_id=planta_id)

            elif perfil.perfil_id in [6]:
                # Filtra las órdenes  por las plantas del usuario
                ordenes = ordenes.filter(planta__id__in=plantas_ids)
                if estatus_id:
                    ordenes = ordenes.filter(estatus=estatus_id)
            else:
                # Filtra las órdenes por las plantas del usuario y el usuario creador
                ordenes = ordenes.filter(planta__id__in=plantas_ids, create_by=NoNomina)
                if estatus_id:
                    ordenes = ordenes.filter(estatus=estatus_id)

            if responsable_recibir:
                ordenes = ordenes.filter(persona_recibe=responsable_recibir)
            if estatus_id:
                ordenes = ordenes.filter(estatus=estatus_id)
            if factura:
                if AdjuntosFactura.objects.filter(Factura=factura).exists():
                    adjunto_factura = AdjuntosFactura.objects.filter(Factura=factura).values_list('Folio', flat=True)
                    ordenes = ordenes.filter(folio__in=adjunto_factura)
            if remision:
                if AdjuntosRemision.objects.filter(Remision=remision).exists():
                    adjunto_remision  = AdjuntosRemision.objects.filter(Remision=remision).values_list('Folio', flat=True)
                    ordenes = ordenes.filter(folio__in=adjunto_remision)
            if retorno is not None:
                if retorno != 'false':
                    ordenes = ordenes.filter(folio_orden_salida__isnull=False)
                else:
                    ordenes = ordenes.filter(folio_orden_salida__isnull=True)
            if paqueteria is not None:
                if paqueteria == '0':
                    ordenes = ordenes.filter(paqueteria__isnull=True)
                elif paqueteria != 0 or paqueteria != '0':
                    ordenes = ordenes.filter(paqueteria=paqueteria)

            # Serializa los resultados y devuelve la respuesta
            serializer = TransportistaSerializer(ordenes, many=True)
            return Responses.success(data=serializer.data)

        except CustomUser1.DoesNotExist:
            return Responses.error(data={'msg': 'El usuario no existe'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})

#  VISTAS DE DANIEL VILLARREAL GONZALEZ

class DocumentacionList(APIView):
    def get(self, request):
        documentaciones = Documentacion.objects.all()
        serializer = DocumentacionSerializer(documentaciones, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = DocumentacionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DocumentacionDetail(APIView):
    def get_object(self, pk):
        try:
            return Documentacion.objects.get(pk=pk)
        except Documentacion.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        documentacion = self.get_object(pk)
        serializer = DocumentacionSerializer(documentacion)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        documentacion = self.get_object(pk)
        serializer = DocumentacionSerializer(documentacion, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        documentacion = self.get_object(pk)
        documentacion.is_active = False
        documentacion.save()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


# Apartado para Documentos de tipo factura

class AdjuntosFacturaList(APIView):
    def get(self, request):
        adjuntos = AdjuntosFactura.objects.all()
        serializer = AdjuntosFacturaSerializer(adjuntos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        # Verificar que al menos uno de los archivos esté presente
        if not any([request.FILES.get('Documento_Factura'),
                    request.FILES.get('Documento_Acuse'),
                    request.FILES.get('Documento_Orden_Compra')]):
            return Responses.error(data="Se debe proporcionar al menos un archivo.", status=status.HTTP_400_BAD_REQUEST)

        serializer = AdjuntosFacturaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AdjuntosFacturaDetail(APIView):
    def get_object(self, pk):
        try:
            return AdjuntosFactura.objects.get(pk=pk)
        except AdjuntosFactura.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosFacturaSerializer(adjunto)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosFacturaSerializer(adjunto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        adjunto = self.get_object(pk)
        adjunto.delete()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)

class OrdenEntradaFacturaView(APIView):

    def get(self, request, folio):
        archivos = AdjuntosFactura.objects.filter(Folio=folio)
        serializer = AdjuntosFacturaSerializer(archivos, many=True)
        return Responses.success(data=serializer.data)


# Adjuntos de Remision

class AdjuntosRemisionList(APIView):
    def get(self, request):
        adjuntos = AdjuntosRemision.objects.all()
        serializer = AdjuntosRemisionSerializer(adjuntos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        # Verificar que al menos uno de los archivos esté presente
        if not any([request.FILES.get('Documento_Remision'),
                    request.FILES.get('Documento_Orden_Compra')]):
            return Responses.error(data="Se debe proporcionar al menos un archivo.", status=status.HTTP_400_BAD_REQUEST)

        serializer = AdjuntosRemisionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdjuntosRemisionDetail(APIView):
    def get_object(self, pk):
        try:
            return AdjuntosRemision.objects.get(pk=pk)
        except AdjuntosRemision.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosRemisionSerializer(adjunto)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosRemisionSerializer(adjunto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        adjunto = self.get_object(pk)
        adjunto.delete()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class OrdenEntradaRemisionView(APIView):

    def get(self, request, folio):
        archivos = AdjuntosRemision.objects.filter(Folio=folio)
        serializer = AdjuntosRemisionSerializer(archivos, many=True)
        return Responses.success(data=serializer.data)


# Adjuntos de Paqueteria

class AdjuntosAdjuntosPaqueteriaList(APIView):
    def get(self, request):
        adjuntos = AdjuntosPaqueteria.objects.all()
        serializer = AdjuntosPaqueteriaSerializer(adjuntos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        # Verificar que al menos uno de los archivos esté presente
        if not any([request.FILES.get('Documento_Guia'),
                    request.FILES.get('Documento_Pedimento'),
                    request.FILES.get('Documento_Carta_Porte')]):
            return Responses.error(data="Se debe proporcionar al menos un archivo.", status=status.HTTP_400_BAD_REQUEST)

        serializer = AdjuntosPaqueteriaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdjuntosAdjuntosPaqueteriaDetail(APIView):
    def get_object(self, pk):
        try:
            return AdjuntosPaqueteria.objects.get(pk=pk)
        except AdjuntosPaqueteria.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosPaqueteriaSerializer(adjunto)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosPaqueteriaSerializer(adjunto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        adjunto = self.get_object(pk)
        adjunto.delete()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class OrdenEntradaAdjuntosPaqueteriaView(APIView):

    def get(self, request, folio):
        archivos = AdjuntosPaqueteria.objects.filter(Folio=folio)
        serializer = AdjuntosPaqueteriaSerializer(archivos, many=True)
        return Responses.success(data=serializer.data)

# Adjuntos de RetornoMaterial

class AdjuntosAdjuntosRetornoMaterialList(APIView):
    def get(self, request):
        adjuntos = AdjuntosRetornoMaterial.objects.all()
        serializer = AdjuntosRetornoMaterialSerializer(adjuntos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        # Verificar que al menos uno de los archivos esté presente
        if not any([request.FILES.get('Documento_Salida'),
                    request.FILES.get('Documento_Orden_compra'),
                    request.FILES.get('Documento_Remision')]):
            return Responses.error(data="Se debe proporcionar al menos un archivo.", status=status.HTTP_400_BAD_REQUEST)

        serializer = AdjuntosRetornoMaterialSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AdjuntosAdjuntosRetornoMaterialDetail(APIView):
    def get_object(self, pk):
        try:
            return AdjuntosRetornoMaterial.objects.get(pk=pk)
        except AdjuntosRetornoMaterial.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosRetornoMaterialSerializer(adjunto)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        adjunto = self.get_object(pk)
        serializer = AdjuntosRetornoMaterialSerializer(adjunto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        adjunto = self.get_object(pk)
        adjunto.delete()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)

class OrdenEntradaAdjuntosRetornoMaterialView(APIView):

    def get(self, request, folio):
        archivos = AdjuntosRetornoMaterial.objects.filter(Folio=folio)
        serializer = AdjuntosRetornoMaterialSerializer(archivos, many=True)
        return Responses.success(data=serializer.data)



# Catalogo de Paqueterias

class PaqueteriaList(APIView):
    def get(self, request):
        paqueterias = Paqueteria.objects.filter(is_active=True)
        serializer = PaqueteriaSerializer(paqueterias, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        # Verificar que se envíen todos los datos requeridos

        clave = request.data.get('Clave')
        Descripcion = request.data.get('Descripcion')
        is_active = request.data.get('is_active')
        clave_upper = clave.upper()

        if Paqueteria.objects.filter(Clave__iexact=clave_upper, is_active=True).exists():
            return Responses.success(data='ya existente una Paqueteria con esta clave.', status=status.HTTP_400_BAD_REQUEST)

        if not clave:

            return Responses.success(data='La Clave no puede estar Vacia ', status=status.HTTP_400_BAD_REQUEST)

        if not Descripcion:

            return Responses.success(data='La Descripcion no puede estar Vacia ', status=status.HTTP_400_BAD_REQUEST)

        serializer = PaqueteriaSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)

        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PaqueteriaDetail(APIView):
    def get_object(self, pk):
        try:
            return Paqueteria.objects.get(pk=pk)
        except Paqueteria.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        Paqueteria = self.get_object(pk)
        serializer = PaqueteriaSerializer(Paqueteria)
        return Responses.success(data=serializer.data)

    # @csrf_exempt
    def put(self, request, pk):
        Paqueteria = self.get_object(pk)
        serializer = PaqueteriaSerializer(Paqueteria, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        Paqueteria = self.get_object(pk)
        Paqueteria.is_active=False
        Paqueteria.save()
        # Paqueteria.delete()
        return Responses.success(data='Eliminado Correctamente')


class BuscarFoliosEstatus(APIView):
    def get(self, request):
        folio = request.GET.get('folio', '')

        if not folio:
            return Responses.error(message='No se proporcionó ningún término de búsqueda.',
                                   status=status.HTTP_400_BAD_REQUEST)

        # Buscar en el modelo EncabezadoOrdenSalida donde el estatus es 7 y el folio contiene el término de búsqueda
        folios = EncabezadoOrdenSalida.objects.filter(estatus=7, folio__icontains=folio)

        if folios.exists():
            folios_data = list(folios.values('folio','planta'))  # Reemplaza los campos por los que necesitas
            return Responses.success(message='Folios encontrados con éxito.', data=folios_data,
                                     status=status.HTTP_200_OK)
        else:
            return Responses.error(
                message='No se encontraron folios con el estatus 7 y el término de búsqueda proporcionado.',
                status=status.HTTP_404_NOT_FOUND)

class ActualizarEstatusTransportista(APIView):
    def post(self, request):
        # Obtener el folio de los query params
        folio = request.query_params.get('folio', None)
        nuevo_estatus = request.query_params.get('estatus', None)  # Enviar el nuevo estatus en el cuerpo de la petición

        if not folio:
            return Responses.error(message='Folio no proporcionado', status=status.HTTP_400_BAD_REQUEST)

        if not nuevo_estatus:
            return Responses.error(message='Estatus no proporcionado', status=status.HTTP_400_BAD_REQUEST)

        try:
            # Buscar el transportista con el folio proporcionado
            transportista = Transportista.objects.get(folio=folio)

            # Actualizar el estatus
            transportista.estatus = nuevo_estatus
            transportista.save()

            return Responses.success(message='Estatus actualizado correctamente',
                                     data={'folio': transportista.folio, 'estatus': transportista.estatus},
                                     status=status.HTTP_200_OK)
        except Transportista.DoesNotExist:
            return Responses.error(message='Transportista no encontrado', status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Responses.error(message=str(e), status=status.HTTP_500_INTERNAL_SERVER_ERROR)

<<<<<<< HEAD
=======

>>>>>>> embCamb
from django.http import JsonResponse
import logging

# Configuración de la conexión
DATABASE_CONFIG = {
    'username': 'mcxapps',
    # 'password': 'c0t0n3l',
    # 'host': '0982621db1.corp.quimmco.com.mx',
    'password': 'mcx4ppsd3v',
    'host': 'devdb1.corp.quimmco.com.mx',
    'port': '1531',
    'sid': 'EBSP'
}

# Configuración de logging para ver mensajes en la consola o logs
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


def get_po_lines(request):
    # Obtener los parámetros 'order_number' y 'planta' desde los query params
    order_number = request.GET.get('order_number')
    planta_clave = request.GET.get('planta')

    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro order_number es obligatorio'}, status=400)

    # Obtener la clave de la planta usando el ID proporcionado
    ClavePlanta = Planta.objects.get(id=planta_clave).ClavePlanta

    # Cambiar 'MCM' a 'MCX' si es necesario
    if ClavePlanta == 'MCM' or ClavePlanta == 'TEN':
        ClavePlanta = 'MCX'

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])

    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta
        cursor = connection.cursor()

        # Modificar la consulta para incluir también ClavePlanta
        query = "SELECT * FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number AND SUBSTR(ORG_NAME,4,4) = :clave_planta"

        # Ejecutar la consulta pasando los parámetros en una sola tupla
        cursor.execute(query, {'order_number': order_number, 'clave_planta': ClavePlanta})

        # Obtener los resultados
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        # Retornar los datos en formato JSON
        return JsonResponse({'estatus': 'success', 'data': data}, safe=False)

    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})

    finally:
        # Cerrar la conexión
        if connection:
            connection.close()



def validate_po_order(request):
    # Obtener el parámetro 'order_number' desde el query param
    order_number = request.GET.get('order_number')
    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro order_number es obligatorio'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])

    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        cursor.execute(query, [order_number])

        # Obtener el resultado
        count_result = cursor.fetchone()[0]

        # Validar si la orden existe o no
        if count_result > 0:
            return JsonResponse({'estatus': 'success', 'valid': True, 'message': 'Orden de compra válida'})
        else:
            return JsonResponse({'estatus': 'success', 'valid': False, 'message': 'Orden de compra no encontrada'})

    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})

    finally:
        # Cerrar la conexión
        if connection:
            connection.close()
