import os
from django.core.mail import EmailMultiAlternatives
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone  # Importar timezone
from django.core.mail import send_mail
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.views import APIView
from OSQuestum import settings
from OrdenEntrada.models import Transportista, OrdenEntrada, EstatusOE
from OrdenSalida.models import OrdenesDetalleFlujoAprobacion, EncabezadoOrdenSalida, EstatusOrdenSalida, \
    DetalleOrdenSalida, Log_Orden, Proveedor, ClaveRequerimiento
from OrdenSalida.views import send_mail_with_attachments
from utils.responses import Responses
from .models import FlujoAprobacion, FlujoAprobacionOE, OrdenesDetalleFlujoAprobacionOE
from .serializers import FlujoAprobacionSerializer, OrdenesDetalleFlujoAprobacionSerializer, \
    FlujoAprobacionOESerializer, DetalleFlujoAprobacionOESerializer
from usuario.models import Planta, CustomUser1, PlantasUsuario, Perfil
from django.db import models
from django.utils import timezone


# Create your views here.

class FlujoAprobacionList(APIView):
    def get(self, request):
        try:
            flujo = FlujoAprobacion.objects.all().order_by('nivel_aprobacion')
            planta_id = self.request.query_params.get('planta_id')
            tipo_orden = self.request.query_params.get('tipo_orden_id')

            # Aplicar filtros si existen parámetros de consulta
            if planta_id:
                flujo = flujo.filter(planta_id=planta_id)
            if tipo_orden:
                flujo = flujo.filter(tipo_orden_id=tipo_orden)

            serializer = FlujoAprobacionSerializer(flujo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            # Verificar campos requeridos
            required_fields = ['planta', 'tipo_orden', 'perfil_id', 'activo']
            for field in required_fields:
                if field not in request.data:
                    return Responses.error(data={f'El campo {field} es requerido.'})

            # Obtener datos del request
            planta_id = request.data.get('planta')
            tipo_orden = request.data.get('tipo_orden')
            perfil_id = request.data.get('perfil_id')
            activo = request.data.get('activo')
            monto = request.data.get('monto')
            clave_requerimiento = request.data.get('clave_requerimiento')

            # Validar si ya existe un registro activo con los mismos parámetros
            flujo_valida = FlujoAprobacion.objects.filter(
                planta_id=planta_id,
                tipo_orden=tipo_orden,
                perfil_id=perfil_id,
                activo=True
            ).first()

            if flujo_valida:
                Descripcion_perfil = Perfil.objects.get(id=perfil_id)
                # Si existe un registro, devolver un error
                return Responses.error(
                    data={f'Ya existe un aprobador {Descripcion_perfil.nombre} para este motivo de salida.'},
                    status=400)

            # Filtrar aprobadores válidos para la planta especificada
            valida_perfil = PlantasUsuario.objects.filter(ClavePlanta=planta_id, aprobador=True)
            usuario_aprobador = valida_perfil.filter(
                NoNomina__in=CustomUser1.objects.filter(is_active=True, perfil_id=perfil_id).values_list('NoNomina',
                                                                                                         flat=True)
            ).first()

            # Verificar si se encontró un aprobador válido
            if usuario_aprobador:
                aprobador = CustomUser1.objects.filter(NoNomina=usuario_aprobador.NoNomina).first()
                if aprobador:
                    print(f"Aprobador encontrado: {aprobador.name}")

                    # Validar que la planta existe
                    if not Planta.objects.filter(id=planta_id).exists():
                        return Responses.error(data={'La planta proporcionada no existe.'})

                    planta = Planta.objects.get(id=planta_id)

                    # Obtener el máximo nivel de aprobación actual para la planta y tipo de orden
                    max_nivel_aprobacion = FlujoAprobacion.objects.filter(
                        planta=planta,
                        tipo_orden=tipo_orden,
                        activo=True
                    ).aggregate(models.Max('nivel_aprobacion'))['nivel_aprobacion__max']

                    # Determinar el nuevo nivel de aprobación
                    nuevo_nivel_aprobacion = max_nivel_aprobacion + 1 if max_nivel_aprobacion is not None else 1

                    # Crear un nuevo registro de FlujoAprobacion
                    flujo = FlujoAprobacion.objects.create(
                        planta=planta,
                        tipo_orden_id=tipo_orden,
                        perfil_id=perfil_id,
                        activo=activo,
                        nivel_aprobacion=nuevo_nivel_aprobacion,
                        monto=monto,
                        clave_requerimiento=clave_requerimiento
                    )

                    serializer = FlujoAprobacionSerializer(flujo)
                    return Responses.success(data=serializer.data)
            else:
                return Responses.error(data={'No existe un usuario aprobador para ese perfil en la planta.'},
                                       status=405)

        except Exception as e:
            print(e)
            return Responses.error(data={'Error en el servicio'}, message=str(e))

    def put(self, request):
        try:
            flujos = request.data.get('flujo')
            # validar que no se repita el orden en el request
            ordenes = set()
            for item in flujos:
                orden = item.get('orden')
                if orden in ordenes:
                    return Responses.error({'message': f'El número de orden {orden} está duplicado.'})
                ordenes.add(orden)

            # actualizar cada flujo
            for item in flujos:
                if len(FlujoAprobacion.objects.filter(id=item.get('id'))) > 0:
                    get_flujo = FlujoAprobacion.objects.get(id=item.get('id'))
                    get_flujo.nivel_aprobacion = item.get('orden')
                    get_flujo.save()
                else:
                    return Responses.error({'message': f'No existe el id {item.get("id")}.'})
            # respuesta
            return Responses.updated()
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class FlujoAprobacionDetail(APIView):
    def get_object(self, pk):
        try:
            return FlujoAprobacion.objects.get(pk=pk)
        except FlujoAprobacion.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El Aprobador proporcionado no existe.'})

    def get(self, request, pk):
        flujo = self.get_object(pk)
        serializer = FlujoAprobacionSerializer(flujo)
        return Responses.success(data=serializer.data)

    def delete(self, request, pk):
        flujo = self.get_object(pk)
        nivel_eliminar = flujo.nivel_aprobacion

        flujo.delete()

        # Reorganizar los niveles
        FlujoAprobacion.objects.filter(nivel_aprobacion__gt=nivel_eliminar).update(
            nivel_aprobacion=models.F('nivel_aprobacion') - 1)

        return Responses.deleted(status=204)


class OrdenesDetalleFlujoAprobacionList(APIView):
    def get(self, request):
        try:
            detalle = OrdenesDetalleFlujoAprobacion.objects.all().order_by('id')
            serializer = OrdenesDetalleFlujoAprobacionSerializer(detalle, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


# Para actualizar los estatus de la orden
class OrdenesDetalleFlujoAprobacionDetail(APIView):
    def get_object(self, pk):
        try:
            return OrdenesDetalleFlujoAprobacion.objects.get(pk=pk)
        except OrdenesDetalleFlujoAprobacion.DoesNotExist:
            raise NotFound('Objeto no encontrado')

    def get(self, request, pk):
        flujo = self.get_object(pk)
        serializer = OrdenesDetalleFlujoAprobacionSerializer(flujo)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            flujo = self.get_object(pk)
            get_orden = EncabezadoOrdenSalida.objects.get(folio=flujo.folio, tipo_orden=flujo.orden.tipo_orden)
            aprobado = request.data.get('aprobado')
            if aprobado == 0:  # Si 'aprobado' viene como string en el request, comparamos con '0'
                # Actualiza todos los registros relacionados al folio del flujo
                OrdenesDetalleFlujoAprobacion.objects.filter(folio=flujo.folio).update(aprobado=0,fecha_estatus=timezone.now())
            else :

                flujo.aprobado = aprobado
                flujo.fecha_estatus = timezone.now()
                flujo.save()

            # Validar cuántos aprobadores han aprobado la orden
            list_aprobadores = OrdenesDetalleFlujoAprobacion.objects.filter(folio=flujo.folio).exclude(aprobado=3)

            # Verifica si todos los registros filtrados tienen el campo 'aprobado' igual a 1 (aprobado) o 0 (rechazado)
            todos_aprobados = list_aprobadores.filter(aprobado=1).count() == list_aprobadores.count()
            todos_rechazados = OrdenesDetalleFlujoAprobacion.objects.filter(folio=flujo.folio,aprobado=0).count() == list_aprobadores.count()
            if todos_aprobados:
                # Todos los aprobadores han aprobado la orden
                estatus = EstatusOrdenSalida.objects.get(nombre='Aprobada')
                get_orden.estatus = estatus
                get_orden.save()

                log = Log_Orden.objects.create(
                    folio=flujo.folio,
                    estatus=2,
                    descripcion='Todos Aceptaron la Orden'
                )

                # Enviar correo al solicitante indicando que la orden ha sido aprobada
                self.enviar_correo_orden_aprobada(get_orden, flujo.folio, 'La orden de salida ha sido aprobada',
                                                  'Se ha aprobado la siguiente orden de salida:')

            elif todos_rechazados:
                # Todos los aprobadores han rechazado la orden
                estatus = EstatusOrdenSalida.objects.get(nombre='Rechazada')
                get_orden.estatus = estatus
                get_orden.save()

                log = Log_Orden.objects.create(
                    folio=flujo.folio,
                    estatus=5,
                    descripcion='La orden de salida ha sido Rechazada por los aprobadores'
                )

                # Enviar correo al solicitante indicando que la orden ha sido rechazada
                self.enviar_correo_orden_aprobada(get_orden, flujo.folio, 'La orden de salida ha sido rechazada',
                                                  'Se ha rechazado la siguiente orden de salida:')

            else:
                # Buscar el siguiente aprobador pendiente
                siguiente_aprobador = self.buscar_siguiente_aprobador(get_orden, flujo.folio)

                if siguiente_aprobador:
                    # Enviar correo al siguiente aprobador
                    self.enviar_correo_a_siguiente_aprobador(get_orden, siguiente_aprobador, flujo.folio)

            serializer = OrdenesDetalleFlujoAprobacionSerializer(flujo)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def buscar_siguiente_aprobador(self, get_orden, folio):
        # Obtener el monto total de la orden
        total = sum(
            detalle.cantidad * detalle.Costo_Material for detalle in DetalleOrdenSalida.objects.filter(folio=folio))

        # Obtener los flujos de aprobación ordenados por nivel de aprobación
        flujo_general = FlujoAprobacion.objects.filter(
            Q(monto__isnull=True),
            planta_id=get_orden.planta.id,
            tipo_orden_id=get_orden.tipo_orden.id,
            activo=True
        )

        flujo_monto = FlujoAprobacion.objects.filter(
            monto__lt=total,
            planta_id=get_orden.planta.id,
            tipo_orden_id=get_orden.tipo_orden.id,
            activo=True
        )

        flujo_aprobacion = list(flujo_general) + list(flujo_monto)
        flujo_aprobacion = sorted(flujo_aprobacion, key=lambda x: x.nivel_aprobacion)

        # Buscar el siguiente aprobador en el flujo
        for item in flujo_aprobacion:
            usuarios = CustomUser1.objects.filter(perfil_id=item.perfil.id, is_active=True).exclude(
                NoNomina=get_orden.usuario_creacion)

            for usuario in usuarios:
                if PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina, ClavePlanta=get_orden.planta,
                                                 aprobador=True).exists():
                    detalle_flujo = OrdenesDetalleFlujoAprobacion.objects.filter(
                        folio=folio,
                        perfil_aprobador_id=usuario.perfil.id,
                        aprobador_id=usuario.id,
                        aprobado=2  # No aprobado aún
                    ).first()

                    if detalle_flujo:
                        # Retornar el detalle_flujo encontrado
                        return detalle_flujo

        return None

    def enviar_correo_a_siguiente_aprobador(self, get_orden, siguiente_aprobador, folio):
        get_tipo_orden = get_orden.tipo_orden
        get_planta = get_orden.planta
        get_user = CustomUser1.objects.get(NoNomina=get_orden.usuario_creacion)
        get_estatus = get_orden.estatus
        detalles_orden = DetalleOrdenSalida.objects.filter(folio=folio)

        # Preparar datos del correo
        nombre_aprobador = siguiente_aprobador.aprobador.name  # Obtener el nombre del aprobador del detalle_flujo
        aprobador_data = {
            'email': siguiente_aprobador.aprobador.email,
            'nombre_aprobador': nombre_aprobador,
            'id_detalle_flujo': siguiente_aprobador.id  # Obtener directamente el id del detalle_flujo
        }

        cargo = 'Si' if get_orden.cargo else 'No'
        regresa = 'Si' if get_orden.regresa else 'No'
        proveedor = get_orden.cliente_proveedor if get_orden.cliente_proveedor else None

        project_base_directory = settings.BASE_DIR
        directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Orden')

        # Obtener archivos adjuntos
        attachments = []
        if os.path.exists(directory_path) and os.path.isdir(directory_path):
            for filename in os.listdir(directory_path):
                file_path = os.path.join(directory_path, filename)
                if os.path.isfile(file_path):
                    attachments.append(file_path)
        else:
            print(f"La ruta especificada no existe o no es un directorio: {directory_path}")

        interplanta = None
        if get_orden.cliente_proveedor is not None:
            proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor).razon_social
        else:
            proveedor = None
            interplanta = Planta.objects.get(id=get_orden.id_plantadestino).Planta

        # Enviar el correo electrónico al siguiente aprobador
        asunto = 'Orden de salida generada - ' + folio
        mensaje_html = render_to_string('correo_template.html', {
            'folio': folio,
            'tipo_orden': get_tipo_orden.nombre,
            'clave_requerimiento': ClaveRequerimiento.objects.get(id=get_orden.clave_requerimiento).Nombre if get_orden.clave_requerimiento else "No",
            'planta': get_planta.Planta,
            'cliente_proveedor': proveedor,
            'Planta_Destino': interplanta,
            'rfc_proveedor': get_orden.rfc_proveedor,
            'monto': sum(detalle.cantidad * detalle.Costo_Material for detalle in detalles_orden),
            'cargo': cargo,
            'fecha_orden_salida': get_orden.fecha_orden_salida,
            'regresa': regresa,
            'fecha_regreso': get_orden.fecha_regreso,
            'solicitante': get_user.name,
            'estatus': get_estatus.nombre,
            'aprobador': aprobador_data.get('nombre_aprobador'),
            'id_detalle_flujo': aprobador_data.get('id_detalle_flujo'),
            # Incluir id_detalle_flujo en el contexto del correo
            'detalles_orden': detalles_orden
        })
        mensaje_texto = strip_tags(mensaje_html)

        send_mail_with_attachments(asunto=asunto, mensaje_texto=mensaje_texto, from_email='notificaciones@questum.com',
                                   recipient_list=[aprobador_data.get('email').strip()], html_message=mensaje_html,
                                   attachments=attachments)

    def enviar_correo_orden_aprobada(self, get_orden, folio, titulo, parrafo):
        get_user = CustomUser1.objects.get(NoNomina=get_orden.usuario_creacion)
        detalles_orden = DetalleOrdenSalida.objects.filter(folio=folio)

        cargo = 'Si' if get_orden.cargo else 'No'
        regresa = 'Si' if get_orden.regresa else 'No'
        proveedor = get_orden.cliente_proveedor if get_orden.cliente_proveedor else None

        asunto = titulo + ' - ' + folio

        interplanta = None
        if get_orden.cliente_proveedor is not None:
            proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor).razon_social
        else:
            proveedor = None
            interplanta = Planta.objects.get(id=get_orden.id_plantadestino).Planta
        
        if get_orden.clave_requerimiento is not None:
            clave_requerimiento = ClaveRequerimiento.objects.get(id=get_orden.clave_requerimiento).Nombre
        else:
            clave_requerimiento = None

        mensaje_html = render_to_string('correo_estatus_orden.html', {
            'titulo': titulo if titulo else "No",
            'parrafo': parrafo if parrafo else "No",
            'folio': folio if folio else "No",
            'tipo_orden': get_orden.tipo_orden.nombre if get_orden.tipo_orden and get_orden.tipo_orden.nombre else "No",
            'clave_requerimiento': clave_requerimiento if clave_requerimiento else "No",
            'planta': get_orden.planta.Planta if get_orden.planta and get_orden.planta.Planta else "No",
            'cliente_proveedor': proveedor if proveedor else "No",
            'Planta_Destino': interplanta if interplanta else "No",
            'monto': sum(detalle.cantidad * detalle.Costo_Material for detalle in detalles_orden) if detalles_orden else 0,
            'cargo': cargo if cargo else "No",
            'fecha_orden_salida': get_orden.fecha_orden_salida if get_orden.fecha_orden_salida else "No",
            'regresa': regresa if regresa else "No",
            'fecha_regreso': get_orden.fecha_regreso if get_orden.fecha_regreso else "No",
            'solicitante': get_user.name if get_user and get_user.name else "No",
            'estatus': get_orden.estatus.nombre if get_orden.estatus and get_orden.estatus.nombre else "No",
            'detalles_orden': detalles_orden if detalles_orden else "No"
        })

        mensaje_texto = strip_tags(mensaje_html)

        send_mail(asunto, mensaje_texto, 'notificaciones@questum.com',
                  [get_user.email.strip()], html_message=mensaje_html)


# Función para enviar correo con archivos adjuntos

def send_mail_with_attachments(asunto, mensaje_texto, from_email, recipient_list, html_message=None, attachments=None):
    try:
        # Crear el objeto EmailMultiAlternatives
        email = EmailMultiAlternatives(subject=asunto, body=mensaje_texto, from_email=from_email, to=recipient_list)

        # Adjuntar contenido alternativo HTML si está disponible
        if html_message:
            email.attach_alternative(html_message, "text/html")
        # Renombrar archivos
        # Adjuntar archivos si están disponibles
        if attachments:
            for attachment in reversed(attachments):
                email.attach_file(attachment)

        # Enviar el correo
        email.send()
        print("Correo enviado exitosamente.")
    except Exception as e:
        print(f"Error al enviar el correo: {e}")


# Flujo del FlujoAprobacionOE

class FlujoAprobacionOEList(APIView):
    def get(self, request):
        try:
            flujo = FlujoAprobacionOE.objects.filter(is_active=True).order_by('id')
            serializer = FlujoAprobacionOESerializer(flujo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(message='Error en el servicio', data={'msg': 'Error en el servicio', 'ex': str(e)},
                                   status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # Obteniendo planta del request
            planta_id = request.data.get('planta')
            perfil_id = request.data.get('perfil')
            #
            # # Verificando si la planta existe en los datos
            if not planta_id:
                return Responses.error(message='Planta no proporcionada', data={'msg': 'Debe proporcionar una planta'},
                                       status=status.HTTP_400_BAD_REQUEST)  # Verificando si la planta existe en los datos

            # Verificando si el perfil ya está registrado como parobador de planta.

            if FlujoAprobacionOE.objects.filter(perfil_id=perfil_id, planta=planta_id, is_active=True).exists():
                return Responses.error(message='Perfil ya asignado como aprobador',
                                       data={'msg': 'Este perfil ya fue asignado a la planta'},
                                       status=status.HTTP_400_BAD_REQUEST)

            # Verifica si existe un aprobador para esa planta y con ese perfil.

            if not PlantasUsuario.objects.filter(aprobador=True, id_perfil=perfil_id, ClavePlanta=planta_id,is_active=True).exists():
                return Responses.error(message='No existe ningún usuario aprobador',
                                       data={'msg': 'Necesitas Asignar Aprobador con el Perfil'},
                                       status=status.HTTP_400_BAD_REQUEST)

            # Buscando el nivel de aprobación actual de la planta
            max_nivel_aprobacion = FlujoAprobacionOE.objects.filter(planta_id=planta_id, is_active=True).aggregate(
                max_nivel=models.Max('nivel_aprobacion'))['max_nivel'] or 0

            # Determinando el siguiente nivel de aprobación
            nivel_aprobacion = max_nivel_aprobacion + 1

            # Preparando los datos para serializar
            data = request.data.copy()
            data['nivel_aprobacion'] = nivel_aprobacion

            # Serializando y guardando el flujo de aprobación
            serializer = FlujoAprobacionOESerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
            return Responses.error(message='Datos inválidos', data=serializer.errors,
                                   status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            print(e)
            return Responses.error(message='Error en el servicio', data={'Error en el servicio ex': str(e)},
                                   status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FlujoAprobacionOEDetail(APIView):
    def get_object(self, pk):
        try:
            return FlujoAprobacionOE.objects.get(pk=pk)
        except FlujoAprobacionOE.DoesNotExist:
            return None

    def get(self, request, pk):
        flujo = self.get_object(pk)
        if flujo:
            serializer = FlujoAprobacionOESerializer(flujo)
            return Responses.success(data=serializer.data)
        else:
            return Responses.error(message='Registro no encontrado',
                                   data={'El flujo de aprobación con ese ID no existe.'},
                                   status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        flujo = self.get_object(pk)
        if flujo:
            serializer = FlujoAprobacionOESerializer(flujo, data=request.data)
            if serializer.is_valid():
                serializer.save()

                # Desactivar el registro y reordenar los niveles de aprobación
                if not flujo.is_active:
                    self.reorder_nivel_aprobacion(flujo.planta_id)

                return Responses.updated(data=serializer.data, status=status.HTTP_200_OK)
            return Responses.error(message='Datos inválidos', data=serializer.errors,
                                   status=status.HTTP_400_BAD_REQUEST)
        else:
            return Responses.error(message='Registro no encontrado',
                                   data={'El flujo de aprobación con ese ID no existe.'},
                                   status=status.HTTP_404_NOT_FOUND)

    def reorder_nivel_aprobacion(self, planta_id):
        # Obtener todos los registros activos para la planta específica
        active_records = FlujoAprobacionOE.objects.filter(planta_id=planta_id, is_active=True).order_by(
            'nivel_aprobacion')

        # Reenumerar los niveles de aprobación
        for index, record in enumerate(active_records, start=1):
            record.nivel_aprobacion = index
            record.save()

    def delete(self, request, pk):
        flujo = self.get_object(pk)
        if flujo:
            flujo.delete()
            return Responses.deleted(message='Registro eliminado exitosamente', status=status.HTTP_204_NO_CONTENT)
        else:
            return Responses.error(message='Registro no encontrado',
                                   data={'El flujo de aprobación con ese ID no existe.'},
                                   status=status.HTTP_404_NOT_FOUND)


# Traer me el flujo de aporbacion por planta
class FlujoAprobacionOEPlanta(APIView):

    def get(self, request, pk):
        try:
            flujo = FlujoAprobacionOE.objects.filter(planta_id=pk, is_active=True).order_by('nivel_aprobacion')
            serializer = FlujoAprobacionOESerializer(flujo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class EnviarFlujoOrdenEntrada(APIView):

    def post(self, request):
        try:
            folio = request.data.get('folio')
            planta_id = request.data.get('planta')

            # Validar que se envíen los parámetros requeridos
            if not folio or not planta_id:
                return Responses.error(message='Folio y Planta son requeridos.', status=status.HTTP_400_BAD_REQUEST)

            # Obtener la planta
            try:
                planta = Planta.objects.get(id=planta_id)
            except Planta.DoesNotExist:
                return Responses.error(message='La planta proporcionada no existe.', status=status.HTTP_404_NOT_FOUND)


            # Obtener todos los perfiles aprobadores para la planta (ordenados por nivel de aprobación)
            perfiles_aprobadores = FlujoAprobacionOE.objects.filter(
                planta=planta, is_active=True).order_by('nivel_aprobacion')

            # Verificar si hay perfiles aprobadores configurados
            if not perfiles_aprobadores.exists():
                return Responses.error(message='No hay perfiles de aprobación configurados para esta planta.',
                                       status=status.HTTP_404_NOT_FOUND)

            # Obtener el primer perfil aprobador según el nivel de aprobación más bajo
            primer_perfil_aprobador = perfiles_aprobadores.first()

            # Filtrar aprobadores en PlantasUsuario para el primer perfil
            perfiles_aprobadores_usuario = PlantasUsuario.objects.filter(
                id_perfil=primer_perfil_aprobador.perfil_id,
                ClavePlanta=planta,
                aprobador=True,
                is_active=True
            )
            perfil_nombre = Perfil.objects.get(id=primer_perfil_aprobador.perfil_id).nombre
            # Verificar si hay perfiles aprobadores configurados en PlantasUsuario
            if not perfiles_aprobadores_usuario.exists():
                return Responses.error(message='No Existe Aprobador con el perfil ' + perfil_nombre.upper() + '.',
                                       status=status.HTTP_404_NOT_FOUND)

            # Obtener NoNomina de los aprobadores activos para el primer nivel
            nonomina_list = [perfil.NoNomina for perfil in perfiles_aprobadores_usuario]

            # Obtener la información del primer aprobador
            info_aprobador = CustomUser1.objects.filter(
                NoNomina__in=nonomina_list,
                is_active=True
            )

            if not info_aprobador.exists():
                return Responses.error(message='No hay usuarios de aprobación configurados para esta planta.',
                                       status=status.HTTP_404_NOT_FOUND)

            # Obtener la orden de entrada (Transportista)
            try:
                orden_entrada = Transportista.objects.get(folio=folio)
            except Transportista.DoesNotExist:
                return Responses.error(message='La orden de entrada con el folio '+folio.upper()+' proporcionado no existe.',
                                       status=status.HTTP_404_NOT_FOUND)

            # Enviar correo solo al primer aprobador
            perfil = primer_perfil_aprobador.perfil

            usuarios_a_notificar = info_aprobador.filter(
                NoNomina__in=[perfil_usuario.NoNomina for perfil_usuario in perfiles_aprobadores_usuario if
                              perfil_usuario.id_perfil == perfil.id]
            )
            try:
                orden_entrada_detail = OrdenEntrada.objects.filter(folio=folio)
            except OrdenEntrada.DoesNotExist:
                return Responses.error(
                    message='La orden de entrada con el folio proporcionado no existe.',
                    status=status.HTTP_404_NOT_FOUND
                )

            project_base_directory = settings.BASE_DIR
            directory_path_1 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Factura')
            directory_path_2 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Paqueteria')
            directory_path_3 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Remision')
            directory_path_4 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Retorno_Material')
            directory_path_5 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Guía')
            directory_path_6 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Orden de Compra')
            directory_path_7 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Pedimento')
            directory_path_8 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Carta Porte')
            attachments = []

            if os.path.exists(directory_path_1) and os.path.isdir(directory_path_1):
                for filename in os.listdir(directory_path_1):
                    file_path = os.path.join(directory_path_1, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_2) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_2):
                    file_path = os.path.join(directory_path_2, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_3) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_3):
                    file_path = os.path.join(directory_path_3, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_4) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_4):
                    file_path = os.path.join(directory_path_4, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_5) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_5):
                    file_path = os.path.join(directory_path_5, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_6) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_6):
                    file_path = os.path.join(directory_path_6, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_7) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_7):
                    file_path = os.path.join(directory_path_7, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            if os.path.exists(directory_path_8) and os.path.isdir(directory_path_2):
                for filename in os.listdir(directory_path_8):
                    file_path = os.path.join(directory_path_8, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)

            # pendiente estatus orden
            get_orden = Transportista.objects.filter(folio=folio)
            get_orden.update(estatus=2)

            # Dentro de la vista EnviarFlujoOrdenEntrada
            for usuario in usuarios_a_notificar:
                # Generar cuerpo del correo utilizando la información de la orden de entrada
                asunto = f"Notificación de Aprobación - {folio}"

                mensaje_html = render_to_string('Orden_Entrada_oe.html', {
                    'titulo': 'Aprobación Requerida',
                    'parrafo': f'Tienes una nueva solicitud de aprobación con folio {folio}.',
                    'folio': folio,
                    'nombre_transportista': orden_entrada.nombre,
                    # 'linea_transporte': orden_entrada.linea_transporte.nombre,
                    'linea_paqueteria': orden_entrada.paqueteria,
                    'proveedor': orden_entrada.proveedor.razon_social,
                    'tipo_entrega': dict(Transportista.CATEGORIA_CHOICES).get(orden_entrada.tipo_entrega, ''),
                    'persona_recibe': orden_entrada.persona_recibe,
                    'placas_transporte': orden_entrada.placas_transporte,
                    'planta': orden_entrada.planta.Planta,
                    'fecha_creacion': orden_entrada.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
                    'estatus': 'Pendiente de Aprobación',
                    'perfil_id': primer_perfil_aprobador.perfil.id,  # Incluye perfil_id
                    'orden_entrada_detail': orden_entrada_detail
                })

                mensaje_texto = strip_tags(mensaje_html)

                # Enviar correo al aprobador
                # send_mail(asunto, mensaje_texto, from_email='notificaciones@questum.com',
                #           recipient_list=[usuario.email.strip()], html_message=mensaje_html)

                send_mail_with_attachments(asunto=asunto, mensaje_texto=mensaje_texto,
                                           from_email='notificaciones@questum.com',
                                           recipient_list=[usuario.email.strip()],
                                           html_message=mensaje_html,
                                           attachments=attachments)


            # Registrar todos los aprobadores en OrdenesDetalleFlujoAprobacionOE
            for perfil_aprobador in perfiles_aprobadores:
                perfil_instance = Perfil.objects.get(id=perfil_aprobador.perfil.id)  # Obtener la instancia de Perfil

                # Obtener los aprobadores asociados al perfil actual
                aprobadores_perfil = PlantasUsuario.objects.filter(
                    id_perfil=perfil_instance.id,
                    ClavePlanta=planta,
                    aprobador=True,
                    is_active=True
                )

                for aprobador in aprobadores_perfil:
                    aprobador_instance = CustomUser1.objects.get(NoNomina=aprobador.NoNomina)
                    planta_instance = Planta.objects.get(id=planta.id)

                    OrdenesDetalleFlujoAprobacionOE.objects.create(
                        folio=folio,
                        perfil_aprobador=perfil_instance,  # Instancia de Perfil
                        aprobador=aprobador_instance,  # Instancia de CustomUser1
                        aprobado=2,  # Pendiente
                        planta=planta_instance,  # Instancia de Planta
                        fecha_estatus=timezone.now()  # Usar timezone.now() en lugar de datetime.now()
                    )

            return Responses.success(message='Flujo de aprobación creado exitosamente.', status=status.HTTP_201_CREATED)

        except Exception as e:
            print(e)
            return Responses.error(message='Error en el servicio', data={'ex': str(e)},
                                   status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def pagina_web_aprobada(request):
    if request.method == 'GET':
        folio = request.GET.get('folio')
        action = request.GET.get('action')
        perfil_id = request.GET.get('perfil_id')

        Estatus = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio, perfil_aprobador=perfil_id).values_list('aprobado', flat=True).order_by('-aprobado').first()

        if Estatus == 0:

            return render(request, 'orden_rechazada_modal.html', {'folio': folio, 'rechazada_previamente': True})

        elif Estatus == 1:

            return render(request, 'orden_aprobada_modal.html', {'folio': folio, 'aprobada_previamente': True})

        else:
            #
            if not folio or not action:
                return JsonResponse({
                    'estatus': 'error',
                    'message': 'Folio o acción no proporcionados en el enlace.'
                }, status=status.HTTP_400_BAD_REQUEST)

            try:
                # Filtrar detalles de la orden
                ordenes_detalle = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio, aprobado=2)

                # Obtener la planta asociada al folio
                planta = Transportista.objects.filter(folio=folio).values_list('planta', flat=True).first()
                if not planta:
                    return JsonResponse({
                        'estatus': 'error',
                        'message': 'No se encontró la planta para el folio proporcionado.'
                    }, status=status.HTTP_404_NOT_FOUND)

                # Obtener perfil de aprobación para el primer nivel
                perfil_ap = FlujoAprobacionOE.objects.filter(nivel_aprobacion=1, planta=planta).values_list('perfil',
                                                                                                            flat=True).first()

                # Verificar si el perfil de aprobación del primer nivel está en los detalles de la orden
                if ordenes_detalle.filter(perfil_aprobador=perfil_ap).exists():
                    ordenes_detalle = ordenes_detalle.filter(perfil_aprobador=perfil_ap)
                else:
                    ordenes_detalle = ordenes_detalle.filter(perfil_aprobador=perfil_id)

                if ordenes_detalle.exists():
                    aprobador = ordenes_detalle.values_list('aprobador__NoNomina', flat=True).first()

                    try:
                        orden_entrada = Transportista.objects.get(folio=folio)
                    except Transportista.DoesNotExist:
                        return Responses.error(
                            message='La orden de entrada con el folio proporcionado no existe.',
                            status=status.HTTP_404_NOT_FOUND
                        )

                    try:
                        orden_entrada_detail = OrdenEntrada.objects.filter(folio=folio)
                    except OrdenEntrada.DoesNotExist:
                        return Responses.error(
                            message='La orden de entrada con el folio proporcionado no existe.',
                            status=status.HTTP_404_NOT_FOUND
                        )

                    if aprobador:
                        # Actualizar el estado de la orden de detalle a aprobado
                        ordenes_detalle.update(aprobado=1)

                        # Obtener información del aprobador
                        Nombre_aprobador = CustomUser1.objects.get(NoNomina=aprobador).name
                        siguiente_aprobador = buscar_siguiente_aprobador(folio, planta)

                        if siguiente_aprobador:
                            email = siguiente_aprobador.get('email')
                            nombre = siguiente_aprobador.get('nombre')
                            perfil = siguiente_aprobador.get('perfil')

                            asunto = f"Notificación de Aprobación - {folio}"

                            project_base_directory = settings.BASE_DIR
                            directory_path_1 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Factura')
                            directory_path_2 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Paqueteria')
                            directory_path_3 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Remision')
                            directory_path_4 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Retorno_Material')
                            directory_path_5 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Guía')
                            directory_path_6 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Orden de Compra')
                            directory_path_7 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Pedimento')
                            directory_path_8 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Carta Porte')
                            attachments = []

                            if os.path.exists(directory_path_1) and os.path.isdir(directory_path_1):
                                for filename in os.listdir(directory_path_1):
                                    file_path = os.path.join(directory_path_1, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_2) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_2):
                                    file_path = os.path.join(directory_path_2, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_3) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_3):
                                    file_path = os.path.join(directory_path_3, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_4) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_4):
                                    file_path = os.path.join(directory_path_4, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_5) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_5):
                                    file_path = os.path.join(directory_path_5, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_6) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_6):
                                    file_path = os.path.join(directory_path_6, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_7) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_7):
                                    file_path = os.path.join(directory_path_7, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)

                            if os.path.exists(directory_path_8) and os.path.isdir(directory_path_2):
                                for filename in os.listdir(directory_path_8):
                                    file_path = os.path.join(directory_path_8, filename)
                                    if os.path.isfile(file_path):
                                        attachments.append(file_path)


                            # Generar cuerpo del correo
                            mensaje_html = render_to_string('Orden_Entrada_oe.html', {
                                'titulo': 'Aprobación Requerida',
                                'parrafo': f'Tienes una nueva solicitud de aprobación con folio {folio}.',
                                'folio': folio,
                                'nombre_transportista': orden_entrada.nombre,
                                # 'linea_transporte': orden_entrada.linea_transporte.nombre,
                                'linea_paqueteria': orden_entrada.paqueteria,
                                'proveedor': orden_entrada.proveedor.razon_social,
                                'tipo_entrega': dict(Transportista.CATEGORIA_CHOICES).get(orden_entrada.tipo_entrega, ''),
                                'persona_recibe': orden_entrada.persona_recibe,
                                'placas_transporte': orden_entrada.placas_transporte,
                                'planta': orden_entrada.planta.Planta,
                                'fecha_creacion': orden_entrada.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
                                'estatus': 'Pendiente de Aprobación',
                                'perfil_id': perfil,  # Incluye perfil_id
                                'orden_entrada_detail': orden_entrada_detail  # Incluye detalles

                            })

                            mensaje_texto = strip_tags(mensaje_html)

                            # Enviar correo al siguiente aprobador
                            send_mail_with_attachments(asunto=asunto, mensaje_texto=mensaje_texto,
                                                       from_email='notificaciones@questum.com',
                                                       recipient_list=[email],
                                                       html_message=mensaje_html,
                                                       attachments=attachments)

                            return render(request, 'orden_aprobada_modal.html',{'folio': folio})
                        else:
                            # aprobar estatus orden
                            get_orden = Transportista.objects.filter(folio=folio)
                            get_orden.update(estatus=1)

                            # Enviar correo al creador de la orden cuando no hay más aprobadores pendientes
                            try:
                                creador = Transportista.objects.get(folio=folio).create_by
                                email_creador = CustomUser1.objects.get(NoNomina=creador).email
                                asunto_creador = f"Orden de Salida Aprobada - {folio}"
                                mensaje_html_creador = render_to_string('Orden_Completada_oe.html', {
                                    'titulo': 'Orden de Salida Aprobada',
                                    'folio': folio,
                                    'nombre_transportista': orden_entrada.nombre,
                                    # 'linea_transporte': orden_entrada.linea_transporte.nombre,
                                    'linea_paqueteria': orden_entrada.paqueteria,
                                    'proveedor': orden_entrada.proveedor.razon_social,
                                    'tipo_entrega': dict(Transportista.CATEGORIA_CHOICES).get(orden_entrada.tipo_entrega, ''),
                                    'persona_recibe': orden_entrada.persona_recibe,
                                    'placas_transporte': orden_entrada.placas_transporte,
                                    'planta': orden_entrada.planta.Planta,
                                    'fecha_creacion': orden_entrada.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
                                    'estatus': 'Aprobada'
                                })
                                mensaje_texto_creador = strip_tags(mensaje_html_creador)

                                send_mail(
                                    asunto_creador,
                                    mensaje_texto_creador,
                                    from_email='notificaciones@questum.com',
                                    recipient_list=[email_creador],
                                    html_message=mensaje_html_creador
                                )
                                return render(request, 'orden_aprobada_modal.html',{'folio': folio})
                            except CustomUser1.DoesNotExist:
                                return JsonResponse({
                                    'estatus': 'error',
                                    'message': 'No se pudo encontrar el creador de la orden.'
                                }, status=status.HTTP_404_NOT_FOUND)
                    else:
                        return JsonResponse({
                            'estatus': 'error',
                            'message': 'Aprobador no encontrado para el nivel actual.'
                        }, status=status.HTTP_404_NOT_FOUND)
                else:
                    return JsonResponse({
                        'estatus': 'error',
                        'message': 'No se encontraron órdenes pendientes de aprobación.'
                    }, status=status.HTTP_404_NOT_FOUND)

            except OrdenesDetalleFlujoAprobacionOE.DoesNotExist:
                return JsonResponse({
                    'estatus': 'error',
                    'message': 'Orden no encontrada'
                }, status=status.HTTP_404_NOT_FOUND)
            #

    return Responses.error(
                            message='Peticion Invalida',
                            status=status.HTTP_404_NOT_FOUND
                        )

def buscar_siguiente_aprobador(folio, planta):
    # Obtener los perfiles de aprobación ordenados
    perfiles_flujo = FlujoAprobacionOE.objects.filter(planta=planta, is_active=True).order_by('nivel_aprobacion')

    # Obtener los perfiles aprobados para el folio
    perfiles_aprobados = OrdenesDetalleFlujoAprobacionOE.objects.filter(
        folio=folio,
        aprobado=1
    ).values_list('perfil_aprobador', flat=True)

    siguiente_aprobador = None
    for perfil_flujo in perfiles_flujo:
        if perfil_flujo.perfil.id not in perfiles_aprobados:
            try:
                aprobador = PlantasUsuario.objects.get(
                    id_perfil=perfil_flujo.perfil.id,
                    ClavePlanta=planta,
                    aprobador=True
                )
                usuario = CustomUser1.objects.get(NoNomina=aprobador.NoNomina)
                siguiente_aprobador = {
                    'email': usuario.email,
                    'nombre': usuario.name,
                    'perfil': perfil_flujo.perfil.id
                }
                break
            except (PlantasUsuario.DoesNotExist, CustomUser1.DoesNotExist):
                continue

    return siguiente_aprobador


def pagina_web_rechazada(request):
    if request.method == 'GET':
        folio = request.GET.get('folio')
        perfil_id = request.GET.get('perfil_id')

        if not folio:
            return Responses.error(message='Folio no proporcionado', status=status.HTTP_400_BAD_REQUEST)

        Estatus = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio, perfil_aprobador=perfil_id).values_list('aprobado', flat=True).order_by('-aprobado').first()

        if Estatus == 0:

            return render(request, 'orden_rechazada_modal.html', {'folio': folio, 'rechazada_previamente': True})

        elif Estatus == 1:

            return render(request, 'orden_aprobada_modal.html', {'folio': folio, 'aprobada_previamente': True})

        else:
            #
            try:
                # Obtener todas las órdenes relacionadas con el folio proporcionado
                ordenes = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio)

                if not ordenes.exists():
                    return Responses.error(message='No se encontraron órdenes con el folio proporcionado',
                                           status=status.HTTP_404_NOT_FOUND)

                # Actualizar el estatus de todas las órdenes a "Rechazada"
                ordenes.update(aprobado=0)

                # rechazar estatus orden
                get_orden = Transportista.objects.filter(folio=folio)
                get_orden.update(estatus=3)

                # Obtener el usuario que creó la orden desde el modelo Transportista
                try:
                    transportista = Transportista.objects.get(folio=folio)
                    Nomina_Solicitante = transportista.create_by  # Se obtiene del mismo objeto transportista
                    creador_email = CustomUser1.objects.get(NoNomina=Nomina_Solicitante).email

                except Transportista.DoesNotExist:
                    return Responses.error(message='Transportista no encontrado para el folio proporcionado',
                                           status=status.HTTP_404_NOT_FOUND)
                except CustomUser1.DoesNotExist:
                    return Responses.error(message='Usuario creador no encontrado', status=status.HTTP_404_NOT_FOUND)

                # Enviar un correo electrónico al usuario que creó la orden
                asunto = f"Orden de Salida Rechazada - {folio}"
                mensaje_html = render_to_string('orden_rechazada_oe.html', {
                    'folio': folio,
                    'nombre_transportista': transportista.nombre,
                    # 'linea_transporte': transportista.linea_transporte.nombre,
                    'linea_paqueteria': transportista.paqueteria,
                    'proveedor': transportista.proveedor.razon_social,
                    'tipo_entrega': dict(Transportista.CATEGORIA_CHOICES).get(transportista.tipo_entrega, ''),
                    'persona_recibe': transportista.persona_recibe,
                    'placas_transporte': transportista.placas_transporte,
                    'planta': transportista.planta.Planta,
                    'fecha_creacion': transportista.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
                    'estatus': 'Rechazada'
                })
                mensaje_texto = strip_tags(mensaje_html)

                send_mail(
                    asunto,
                    mensaje_texto,
                    from_email='notificaciones@questum.com',
                    recipient_list=[creador_email],
                    html_message=mensaje_html
                )

            except OrdenesDetalleFlujoAprobacionOE.DoesNotExist:
                # Respuesta de error si no se encuentra la orden
                return Responses.error(message='Orden no encontrada', status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                # Cualquier otro error no controlado
                return Responses.error(message=f'Error inesperado: {str(e)}', status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            #
        return render(request, 'orden_rechazada_modal.html', {'folio': folio})
    else:
        return Responses.error(message='Método no permitido', status=status.HTTP_405_METHOD_NOT_ALLOWED)


class AprobadoresFlujoOrdenEntrada(APIView):

    def get(self, request):
        folio = request.query_params.get('folio')
        try:
            detalle_flujo = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio)
            serializer = DetalleFlujoAprobacionOESerializer(detalle_flujo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

class ReenviarPorAprobador(APIView):

    def post(self, request):
        try:
            folio = request.query_params.get('folio')
            NoNomina = request.query_params.get('NoNomina')

            # Validar que se envíen los parámetros requeridos
            if not folio or not NoNomina:
                return Responses.error(
                    message='Folio y Planta son requeridos.',
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Obtener la información del primer aprobador
            info_aprobador = CustomUser1.objects.get(NoNomina=NoNomina, is_active=True)

            if not info_aprobador:
                return Responses.error(
                    message='No hay usuarios de aprobación configurados para esta planta.',
                    status=status.HTTP_404_NOT_FOUND
                )

            # Obtener la orden de entrada (Transportista)
            try:
                orden_entrada = Transportista.objects.filter(folio=folio).first()
            except Transportista.DoesNotExist:
                return Responses.error(
                    message='La orden de entrada con el folio proporcionado no existe.',
                    status=status.HTTP_404_NOT_FOUND
                )

            # Enviar correo solo al primer aprobador
            if orden_entrada:
                orden_entrada_detail = OrdenEntrada.objects.filter(folio=folio)
                siguiente_aprobador = buscar_siguiente_aprobador(folio, orden_entrada.planta.id)

                if siguiente_aprobador:
                    email = siguiente_aprobador.get('email')
                    nombre = siguiente_aprobador.get('nombre')
                    perfil = siguiente_aprobador.get('perfil')

                    # Generar cuerpo del correo utilizando la información de la orden de entrada
                    asunto = f"Notificación de Aprobación - {folio}"

                    project_base_directory = settings.BASE_DIR
                    directory_path_1 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Factura')
                    directory_path_2 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Paqueteria')
                    directory_path_3 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Remision')
                    directory_path_4 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Retorno_Material')
                    directory_path_5 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Guía')
                    directory_path_6 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Orden de Compra')
                    directory_path_7 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Pedimento')
                    directory_path_8 = os.path.join(project_base_directory, 'OrdenEntradas', folio, 'Carta Porte')
                    attachments = []

                    if os.path.exists(directory_path_1) and os.path.isdir(directory_path_1):
                        for filename in os.listdir(directory_path_1):
                            file_path = os.path.join(directory_path_1, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_2) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_2):
                            file_path = os.path.join(directory_path_2, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_3) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_3):
                            file_path = os.path.join(directory_path_3, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_4) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_4):
                            file_path = os.path.join(directory_path_4, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_5) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_5):
                            file_path = os.path.join(directory_path_5, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_6) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_6):
                            file_path = os.path.join(directory_path_6, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_7) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_7):
                            file_path = os.path.join(directory_path_7, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)

                    if os.path.exists(directory_path_8) and os.path.isdir(directory_path_2):
                        for filename in os.listdir(directory_path_8):
                            file_path = os.path.join(directory_path_8, filename)
                            if os.path.isfile(file_path):
                                attachments.append(file_path)


                    mensaje_html = render_to_string('Orden_Entrada_oe.html', {
                        'titulo': 'Aprobación Requerida',
                        'parrafo': f'Tienes una nueva solicitud de aprobación con folio {folio}.',
                        'folio': folio,
                        'nombre_transportista': orden_entrada.nombre,
                        # 'linea_transporte': orden_entrada.linea_transporte.nombre,
                        'linea_paqueteria': orden_entrada.paqueteria,
                        'proveedor': orden_entrada.proveedor.razon_social,
                        'tipo_entrega': dict(Transportista.CATEGORIA_CHOICES).get(orden_entrada.tipo_entrega, ''),
                        'persona_recibe': orden_entrada.persona_recibe,
                        'placas_transporte': orden_entrada.placas_transporte,
                        'planta': orden_entrada.planta.Planta,
                        'fecha_creacion': orden_entrada.fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
                        'estatus': 'Pendiente de Aprobación',
                        'perfil_id': perfil,  # Incluye perfil_id
                        'orden_entrada_detail': orden_entrada_detail
                    })

                    mensaje_texto = strip_tags(mensaje_html)

                    # Enviar correo al aprobador
                    send_mail_with_attachments(asunto=asunto,
                                               mensaje_texto=mensaje_texto,
                                               from_email='notificaciones@questum.com',
                                               recipient_list=[info_aprobador.email.strip()],
                                               html_message=mensaje_html,
                                               attachments=attachments)

            return Responses.success(
                message='Flujo de aprobación reenviada exitosamente a: ' + info_aprobador.name.strip(),
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            print(e)
            return Responses.error(
                message='Error en el servicio',
                data={'ex': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class BuscarFlujo(APIView):
    def get(self, request):
        folio = request.GET.get('folio', '')

        if not folio:
            return Responses.error(message='No se proporcionó ningún término de búsqueda.',
                                   status=status.HTTP_400_BAD_REQUEST)
        detalle_folio = OrdenesDetalleFlujoAprobacionOE.objects.filter(folio=folio).count()

        if detalle_folio > 0:
            folios_data = True
            return Responses.success(
                message='Folios encontrados con éxito.',
                data=folios_data,
                status=status.HTTP_200_OK)
        else:
            folios_data = False
            return Responses.error(
                message='No se encontraron folios con el estatus 7 y el término de búsqueda proporcionado.',
                data=folios_data,
                status=status.HTTP_404_NOT_FOUND)
