import mimetypes
import qrcode
from io import BytesIO
import os
from datetime import timedelta
from django.core.files.base import ContentFile
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.core.files.base import ContentFile
from django.core.mail import send_mail, EmailMessage
from django.db import connection, transaction
from django.db.models import Q, Count
from django.http import Http404, FileResponse
from django.shortcuts import render, get_object_or_404
from django.template.defaultfilters import time
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.datetime_safe import datetime
from django.utils.html import strip_tags
from django.utils.timezone import make_aware, now
from rest_framework import status
from rest_framework.views import APIView
from flujo_aprobacion.models import FlujoAprobacion
from flujo_aprobacion.serializers import Log_OrdenSerializer
from usuario.models import Planta, PlantasUsuario, CustomUser1
from utils.responses import Responses
from .models import EncabezadoOrdenSalida, TipoOrden, EstatusOrdenSalida, OrdenPlanta, SubTipoOrden, CategoriaAdjunto, \
    Motivos, AdjuntosOrdenes, DetalleOrdenSalida, Proveedor, Transportista, Sello, ClaveRequerimiento, \
    ImagenesAplicativo, OrdenesDetalleFlujoAprobacion, VistaConteoOrdenes, MotivosAdjunto, Log_Orden
from .serializers import EncabezadoOrdenSalidaSerializer, EstatusOrdenSalidaSerializer, \
    OrdenPlantaSerializer, OrdenSerializer, OrdenPlantaDeleteSerializer, OrdenDetSerializer, SubTipoOrdenSerializer, \
    CategoriaAdjuntoSerializer, MotivosSerializer, AdjuntoOrdenesSerializer, DetalleOrdenSalidaSerializer, \
    ProveedorSerializer, TransportistaSerializer, SelloSerializer, ClaveRequerimientoSerializer, \
    ImagenesAplicativoSerializer, VistaConteoOrdenesSerializer, OrdenesDetalleFlujoAprobacionSerializer, \
    MotivosAdjuntoSerializer
from unidecode import unidecode


def pagina_web_aprobada(request):
    aprobador = request.GET.get('aprobador', '')
    id_detalle_flujo = request.GET.get('id_detalle_flujo', '')
    contexto = {'aprobador': aprobador, 'id_detalle_flujo': id_detalle_flujo}
    return render(request, 'orden_aprobada.html', contexto)


def pagina_web_rechazada(request):
    aprobador = request.GET.get('aprobador', '')
    id_detalle_flujo = request.GET.get('id_detalle_flujo', '')
    contexto = {'aprobador': aprobador, 'id_detalle_flujo': id_detalle_flujo}
    return render(request, 'orden_rechazada.html', contexto)


class CrearEncabezadoOrdenSalida(APIView):
   
    def generar_codigo_qr_y_guardar(self, folio):
        try:
            # Contenido del QR
            data = f"Folio: {folio}"  # Cambia esto por el contenido dinámico
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(data)
            qr.make(fit=True)

            # Crear la imagen del QR
            img = qr.make_image(fill_color="black", back_color="white")

            # Guardar la imagen en un buffer
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            buffer.seek(0)

            # Crear un archivo para el campo `codigo_qr`
            qr_filename = f"{folio}_qr.png"
            qr_file = ContentFile(buffer.read(), name=qr_filename)

            adjunto = AdjuntosOrdenes.objects.create(folio=folio,
                                                     id_motivo_id=19,
                                                     archivo_codigo_qr=qr_file)

            # Guardar la instancia del modelo
            return adjunto
        except Exception as e:
            print(e)
            return e

    def filtrar_productos(self, params):
        queryset = EncabezadoOrdenSalida.objects.filter().order_by('id')
        filters = Q()

        for key, value in params.items():
            if value is not None:
                if key == 'folio':
                    filters &= (Q(folio__icontains=unidecode(value)))
                elif key == 'clave_requerimiento':
                    filters &= (Q(clave_requerimiento__icontains=unidecode(value)))
                # elif key == 'regresa':
                #     if value == 'true':
                #         filters &= Q(visible=True)
                #     elif value == 'false':
                #         filters &= Q(visible=False)
                elif key == 'cliente_proveedor':
                    filters &= (Q(cliente_proveedor__icontains=unidecode(value)))
                elif key == 'monto':
                    filters &= Q(monto__icontains=int(value))
                # elif key == 'stock_maximo':
                #     filters &= Q(stock__lte=int(value))
                elif key == 'usuario_creacion':
                    filters &= (Q(usuario_creacion__icontains=unidecode(value)))
                # elif key == 'costo_minimo':
                #     filters &= Q(costo__gte=int(value))
                # elif key == 'costo_maximo':
                #     filters &= Q(costo__lte=int(value))
                # elif key == 'costo_compra_minimo':
                #     filters &= Q(costo_compra__gte=int(value))
                # elif key == 'costo_compra_maximo':
                #     filters &= Q(costo_compra__lte=int(value))

        if filters:
            queryset = queryset.filter(filters)

        return queryset

    def get(self, request):
        try:
            encabezado = EncabezadoOrdenSalida.objects.all().order_by('id')

            params = {
                'folio': request.GET.get('folio', None),
                'tipo_orden': request.GET.get('tipo_orden', None),
                'clave_requerimiento': request.GET.get('clave_requerimiento'),
                'cliente_proveedor ': request.GET.get('cliente_proveedor ', None),
                'monto': request.GET.get('monto', None),
                # 'fecha_orden_salida': request.GET.get('fecha_orden_salida', None),
                'regresa': request.GET.get('regresa', None),
                'cargo': request.GET.get('cargo', None),
                'fecha_regreso': request.GET.get('fecha_regreso', None),
                # 'estatus': request.GET.get('estatus', None),
                # 'planta': request.GET.get('planta', None),
                # 'fecha_creacion': request.GET.get('fecha_creacion', None),
                'usuario_creacion': request.GET.get('usuario_creacion', None)
            }

            queryset = self.filtrar_productos(params)
            # Aplicar paginación
            # page = self.paginate_queryset(encabezado, request)
            # if page is not None:
            serializer = EncabezadoOrdenSalidaSerializer(queryset, many=True)
            # response_data = self.get_paginated_response(serializer.data)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e._str_()})

    def post(self, request):
        try:
            ahora = datetime.now().time()
            inicio = time(8, 0)  # 8:00 a.m.
            fin = time(18, 0)  # 6:00 p.m.

            if inicio <= fin:
                fecha_actual = datetime.now()

                # Obtener los datos del request
                claveplanta = request.data.get('claveplanta')
                clavearea = request.data.get('clavearea')
                tipoOrden = request.data.get('tipo_orden')
                subtipo_orden = request.data.get('Subtipo_orden')
                Atencion_a = request.data.get('Atencion_a')
                Motivo = request.data.get('Motivo')
                Telefono = request.data.get('Telefono')
                clave_requerimiento = request.data.get('clave_requerimiento')
                cliente_proveedor = request.data.get('cliente_proveedor')
                rfc_proveedor = request.data.get('rfc_proveedor')
                Tolva = request.data.get('Tolva')
                monto = request.data.get('monto')
                fecha_orden_salida_str = request.data.get('fecha_orden_salida')

                regresa = request.data.get('regresa')
                cargo = request.data.get('cargo')
                fecha_regreso_str = request.data.get('fecha_regreso')

                id_planta = request.data.get('id_planta')
                estatus = request.data.get('estatus')
                usuario_creacion = request.data.get('usuario_creacion')
                Comentarios = request.data.get('Comentarios')
                id_plantadestino = request.data.get('id_plantadestino')
                folio_exists = request.data.get('folio_exists')
                # Generar el folio
                consecutivo = EncabezadoOrdenSalida.objects.filter(planta_id=id_planta).count() + 1
                folio = f"{claveplanta}-{fecha_actual.year}-{fecha_actual.month:02d}-{clavearea.strip()}-{consecutivo}"

                if fecha_orden_salida_str:
                    fecha_orden_salida = fecha_orden_salida_str.split('T')[0]  # Seleccionar la parte de la fecha
                else:
                    fecha_orden_salida = None

                if fecha_regreso_str:
                    fecha_regreso = fecha_regreso_str.split('T')[0]  # Seleccionar la parte de la fecha
                else:
                    fecha_regreso = None

                # Buscar si ya existe un registro con el folio generado
                # orden_existente = EncabezadoOrdenSalida.objects.filter(folio=folio).first()
                orden_existente = EncabezadoOrdenSalida.objects.filter(Q(folio=folio) | Q(folio=folio_exists)).first()

                if orden_existente:
                    # Actualizar el registro existente
                    orden_existente.tipo_orden_id = tipoOrden
                    orden_existente.subtipo_orden_id = subtipo_orden
                    orden_existente.clavearea = clavearea
                    orden_existente.Atencion_a = Atencion_a
                    orden_existente.Motivo = Motivo
                    orden_existente.Telefono = Telefono
                    orden_existente.clave_requerimiento = clave_requerimiento
                    orden_existente.cliente_proveedor = cliente_proveedor
                    orden_existente.rfc_proveedor = rfc_proveedor
                    orden_existente.Tolva = Tolva
                    orden_existente.monto = monto
                    orden_existente.fecha_orden_salida = fecha_orden_salida
                    orden_existente.regresa = regresa
                    orden_existente.cargo = cargo
                    orden_existente.fecha_regreso = fecha_regreso
                    orden_existente.planta_id = id_planta
                    orden_existente.estatus_id = estatus
                    orden_existente.usuario_creacion = usuario_creacion
                    orden_existente.Comentarios = Comentarios
                    orden_existente.id_plantadestino = id_plantadestino
                    orden_existente.save()  # Guardar los cambios

                    serializer = EncabezadoOrdenSalidaSerializer(orden_existente)
                    return Responses.success(data=serializer.data)
                else:
                    # Crear un nuevo registro
                    nueva_orden = EncabezadoOrdenSalida.objects.create(
                        folio=folio,
                        tipo_orden_id=tipoOrden,
                        subtipo_orden_id=subtipo_orden,
                        clavearea=clavearea,
                        Atencion_a=Atencion_a,
                        Motivo=Motivo,
                        Telefono=Telefono,
                        clave_requerimiento=clave_requerimiento,
                        cliente_proveedor=cliente_proveedor,
                        rfc_proveedor=rfc_proveedor,
                        Tolva=Tolva,
                        monto=monto,
                        fecha_orden_salida=fecha_orden_salida,
                        regresa=regresa,
                        cargo=cargo,
                        fecha_regreso=fecha_regreso,
                        planta_id=id_planta,
                        estatus_id=estatus,
                        usuario_creacion=usuario_creacion,
                        Comentarios=Comentarios,
                        id_plantadestino=id_plantadestino
                    )
                    log = Log_Orden.objects.create(
                        folio=folio,
                        usuario=usuario_creacion,
                        estatus=1
                    )
                    # generar código qr
                    self.generar_codigo_qr_y_guardar(folio)

                    serializer = EncabezadoOrdenSalidaSerializer(nueva_orden)
                    return Responses.success(data=serializer.data)

        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})

    def put(self, request):
        try:
            fecha_regreso = request.data.get('fecha_regreso')
            folio =request.data.get('folio')
            if not fecha_regreso:
                return Responses({'msg': 'fecha_regreso es requerido'}, status=status.HTTP_400_BAD_REQUEST)

            # Busca la orden por el folio
            orden = EncabezadoOrdenSalida.objects.get(folio=folio)

            # Actualiza la fecha_regreso
            orden.fecha_regreso = fecha_regreso
            orden.save()

            # Serializa la orden actualizada
            serializer = EncabezadoOrdenSalidaSerializer(orden)
            return Responses.success(data=serializer.data)

        except Exception as e:
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class ActualizarEstatusOrden(APIView):

    def put(self, request):
        # Convertir el ID del nuevo estatus a entero
        nuevo_estatus_id = request.data.get('nuevo_estatus_id')
        folio = request.data.get('folio')
        usuario = request.data.get('usuario')
        descripcion = request.data.get('descripcion')
        adjunto = request.data.get('adjunto')

        # Buscar la orden por folio
        orden = get_object_or_404(EncabezadoOrdenSalida, folio=folio)

        # Buscar el nuevo estatus por su ID
        if nuevo_estatus_id is not None:
            nuevo_estatus = get_object_or_404(EstatusOrdenSalida, id=int(nuevo_estatus_id))

        # Actualizar el estatus de la orden
        orden.estatus = nuevo_estatus
        orden.save()

        if descripcion is None:
            descripcion = ''  # Cambia el valor de None a una cadena vacía

        # Registrar el cambio de estatus en el log
        log = Log_Orden.objects.create(
            folio=folio,
            usuario=usuario,
            descripcion=descripcion,
            # adjunto=adjunto,
            estatus=nuevo_estatus_id
        )

        # Si el nuevo estatus es 5, enviar notificación de rechazo
        if int(nuevo_estatus_id) == 5:
            try:
                # Obtener información adicional necesaria para el correo
                get_planta = Planta.objects.get(id=orden.planta.id)
                get_tipo_orden = TipoOrden.objects.get(id=orden.tipo_orden.id)
                get_user = CustomUser1.objects.get(NoNomina=orden.usuario_creacion, is_active=True)
                nombre = get_user.name

                # Construir la ruta de la carpeta "Rechazada"
                project_base_directory = settings.BASE_DIR
                directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Rechazada')

                # Obtener archivos adjuntos de la carpeta "Rechazada"
                attachments = []
                if os.path.exists(directory_path) and os.path.isdir(directory_path):
                    for filename in os.listdir(directory_path):
                        file_path = os.path.join(directory_path, filename)
                        if os.path.isfile(file_path):
                            attachments.append(file_path)
                else:
                    print(f"La ruta especificada no existe o no es un directorio: {directory_path}")

                # Construir el mensaje de correo
                asunto = f'Orden {folio} rechazada'
                mensaje_html = render_to_string('correo_rechazo_template.html', {
                    'folio': folio,
                    'tipo_orden': get_tipo_orden.nombre,
                    'planta': get_planta.Planta,
                    'solicitante': nombre,
                    'Motivo del Rechazo': descripcion,
                    'adjunto': adjunto
                })
                mensaje_texto = strip_tags(mensaje_html)

                # Enviar correo electrónico de notificación al usuario_creacion con archivos adjuntos
                send_mail_with_attachments(asunto, mensaje_texto, 'notificaciones@questum.com', [get_user.email], html_message=mensaje_html, attachments=attachments)

                # Retornar la respuesta de éxito
                return Responses.success(data={'message': 'Estatus actualizado correctamente y correo de rechazo enviado.'})

            except Exception as e:
                return Responses.error(data={"error": f"Error al enviar correo de notificación: {str(e)}"}, status=500)

        # Si el estatus no es 5, retornar respuesta de éxito sin enviar correo
        return Responses.success(data={'message': 'Estatus actualizado correctamente'})


# Función para enviar correo electrónico con archivos adjuntos
def send_mail_with_attachments(subject, message, from_email, recipient_list, html_message=None, attachments=[]):
    email = EmailMessage(subject, message, from_email, recipient_list)
    if html_message:
        email.content_subtype = 'html'
        email.body = html_message
    for attachment in attachments:
        email.attach_file(attachment)
    email.send()


class EditarOrden(APIView):

    def put(self, request, folio):
        try:
            # Buscar la orden por el folio
            orden = EncabezadoOrdenSalida.objects.get(folio=folio)

            # Actualizar los campos según los datos proporcionados en la solicitud
            serializer = EncabezadoOrdenSalidaSerializer(orden, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Responses.success(data=serializer.data)
            else:
                return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except EncabezadoOrdenSalida.DoesNotExist:
            return Responses.error(data={"message": "La orden con el folio proporcionado no existe"},
                                   status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Responses.error(data={"message": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CrearDetalleOrdenSalida(APIView):

    def get(self, request):
        detalles = DetalleOrdenSalida.objects.all()
        serializer = DetalleOrdenSalidaSerializer(detalles, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        try:

            # Obtener los datos del request
            folio = request.data.get('folio')
            partida = DetalleOrdenSalida.objects.filter(folio=folio, Retorno='A').count() + 1
            descripcion = request.data.get('descripcion')
            cantidad = request.data.get('cantidad')
            unidad_medida = request.data.get('unidad_medida')
            orden_compra = request.data.get('orden_compra')
            producto = request.data.get('producto')
            costo_material = request.data.get('Costo_Material')
            # orden_id = request.data.get('id_orden')
            Retorno = 'A'

            # Crear la instancia de EncabezadoOrdenSalida

            if not EncabezadoOrdenSalida.objects.filter(folio=folio).exists():
                return Responses.error(data={'message': 'La orden de salida proporcionada no existe'})

            get_orden = EncabezadoOrdenSalida.objects.get(folio=folio)
            orden = DetalleOrdenSalida.objects.create(
                orden=get_orden,
                folio=folio,
                partida=partida,
                descripcion=descripcion,
                cantidad=cantidad,
                unidad_medida=unidad_medida,
                orden_compra=orden_compra,
                producto=producto,
                Costo_Material=costo_material,
                Retorno=Retorno
            )

            # Serializar y devolver la respuesta
            serializer = DetalleOrdenSalidaSerializer(orden)

            return Responses.success(data=serializer.data, status=201)

        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)


class DetalleOrdenSalidaListView(APIView):
<<<<<<< HEAD
=======

>>>>>>> embCamb
    def get(self, request, folio):
        retorno_param = request.query_params.get('retorno', None)

        # Obtener todos los detalles de orden de salida correspondientes al folio
        detalles_orden_salida = DetalleOrdenSalida.objects.filter(folio=folio)

        # Filtrar los detalles de orden de salida según el parámetro de retorno
        if retorno_param is not None:
            detalles_orden_salida = detalles_orden_salida.filter(Retorno=retorno_param)

        # Serializar los detalles de orden de salida
        serializer = DetalleOrdenSalidaSerializer(detalles_orden_salida, many=True)

        # Devolver la respuesta con los detalles de orden de salida serializados
        return Responses.success(data=serializer.data)

    def delete(self, request, detalle_id):
        try:
            # Obtener el detalle de orden de salida por su ID
            detalle = DetalleOrdenSalida.objects.get(id=detalle_id)

            # Eliminar el detalle
            detalle.delete()

            return Responses.success(data={'message': 'Detalle de orden de salida eliminado correctamente'}, status=200)
        except DetalleOrdenSalida.DoesNotExist:
            return Responses.error(data={'message': 'El detalle de orden de salida no existe'}, status=404)
        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)

    def put(self, request, detalle_id):
        try:
            # Obtener el detalle de orden de salida por su ID
            detalle = DetalleOrdenSalida.objects.get(id=detalle_id)

            # Obtener los valores del cuerpo de la solicitud
            folio = request.data.get('folio')
            descripcion = request.data.get('descripcion')
            cantidad = request.data.get('cantidad')
            cantidad_retorno = request.data.get('cantidad_retorno')
            unidad_medida = request.data.get('unidad_medida')
            orden_compra = request.data.get('orden_compra')
            Costo_Material = float(request.data.get('Costo_Material'))
            producto = request.data.get('producto')

            # Calcular la cantidad total
            cantidad_total = detalle.cantidad - cantidad_retorno
            if cantidad_total == 0:
                detalle.Retorno = 'R'
                detalle.save()
            else:
                with transaction.atomic():
                    # Insertar nuevo registro con cantidad a retornar
                    DetalleOrdenSalida.objects.create(
                        folio=detalle.folio,
                        partida=detalle.partida,
                        cantidad=cantidad_retorno,
                        producto=detalle.producto,
                        descripcion=detalle.descripcion,
                        unidad_medida=detalle.unidad_medida,
                        orden_compra=detalle.orden_compra,
                        Costo_Material=detalle.Costo_Material,
                        orden_id=detalle.orden_id,
                        Retorno='R',
                        fecha_retorno=timezone.now().date()

                    )

                    # Actualizar el registro original
                    if cantidad_total > 0:
                        detalle.cantidad = cantidad_total
                        detalle.save()

            return Responses.success(data={'message': 'Detalle de orden de salida actualizado correctamente'},
                                     status=200)

        except DetalleOrdenSalida.DoesNotExist:
            return Responses.error(data={'error': 'El detalle de orden de salida no existe'}, status=404)

        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)

class DetalleOrdenSalidaDetailView(APIView):
    def get(self, request, pk):
        detalle = get_object_or_404(DetalleOrdenSalida, pk=pk)
        serializer = DetalleOrdenSalidaSerializer(detalle)
        return Responses.success(data=serializer.data)
    def put(self, request, pk):
        try:
            # Obtener el DetalleOrdenSalida existente
            detalle_orden_salida = get_object_or_404(DetalleOrdenSalida, pk=pk)

            # Obtener los datos del request
            descripcion = request.data.get('descripcion', detalle_orden_salida.descripcion)
            cantidad = request.data.get('cantidad', detalle_orden_salida.cantidad)
            unidad_medida = request.data.get('unidad_medida', detalle_orden_salida.unidad_medida)
            orden_compra = request.data.get('orden_compra', detalle_orden_salida.orden_compra)
            producto = request.data.get('producto', detalle_orden_salida.producto)
            costo_material = request.data.get('Costo_Material', detalle_orden_salida.Costo_Material)
            Retorno = request.data.get('Retorno', detalle_orden_salida.Retorno)

            # Actualizar el DetalleOrdenSalida
            detalle_orden_salida.descripcion = descripcion
            detalle_orden_salida.cantidad = cantidad
            detalle_orden_salida.unidad_medida = unidad_medida
            detalle_orden_salida.orden_compra = orden_compra
            detalle_orden_salida.producto = producto
            detalle_orden_salida.Costo_Material = costo_material
            detalle_orden_salida.Retorno = Retorno

            detalle_orden_salida.save()

            # Serializar y devolver la respuesta
            serializer = DetalleOrdenSalidaSerializer(detalle_orden_salida)
            return Responses.success(data=serializer.data)

        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)

class OrdenSalidaDetailView(APIView):

    def get(self, request, folio):
        retorno = request.query_params.get('retorno')
        encabezado_orden_salida = EncabezadoOrdenSalida.objects.filter(folio=folio)
        serializer = EncabezadoOrdenSalidaSerializer(encabezado_orden_salida, many=True)
        if retorno == 'true':
            encabezado_orden_salida = EncabezadoOrdenSalida.objects.filter(folio=folio, regresa=True).exists()
            return Responses.success(data={'regresa': encabezado_orden_salida})
        return Responses.success(data=serializer.data)

    def delete(self, request, pk):
        orden = self.get_tipo_orden(pk)
        if orden is None:
            return Responses.error(data={"error": "La orden de salida no encontrado"})

        orden.delete()
        return Responses.success(status=204)


class OrdenesPorPlantasUsuario(APIView):
    def get(self, request, NoNomina):
        try:
            # Obtén las plantas asociadas al usuario
            plantas_usuario = PlantasUsuario.objects.filter(NoNomina=NoNomina)
            plantas_ids = plantas_usuario.values_list('ClavePlanta', flat=True)
            perfil = CustomUser1.objects.get(NoNomina=NoNomina)

            # Obtener los parámetros opcionales de estatus y tipo_orden
            estatus = request.query_params.get('estatus')
            if estatus:
                estatus_id = EstatusOrdenSalida.objects.get(nombre=estatus).id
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
            ordenes = EncabezadoOrdenSalida.objects.all().order_by('-fecha_creacion')

            # Si las fechas están presentes, aplicar el filtro de rango de fechas
            if fecha_inicio and fecha_fin:
                ordenes = ordenes.filter(fecha_creacion__range=[fecha_inicio, fecha_fin])

            # Filtrado adicional basado en el perfil del usuario
            if perfil.perfil_id in [1, 2]:
                # Filtra todas las órdenes de salida
                if estatus_id:
                    ordenes = ordenes.filter(estatus_id=estatus_id)

            elif perfil.perfil_id == 3 :
                # Filtra las órdenes de salida por las plantas del usuario
                ordenes = ordenes.filter(planta__id__in=plantas_ids)
                if estatus_id:
                    ordenes = ordenes.filter(estatus_id=estatus_id)

            elif perfil.perfil_id == 7:
                # Filtra las órdenes de salida por las plantas del usuario
                ordenes = ordenes.filter(planta__id__in=plantas_ids).exclude(estatus_id=1)

            else:
                # Filtra las órdenes de salida por las plantas del usuario y el usuario creador
                ordenes = ordenes.filter(planta__id__in=plantas_ids, usuario_creacion=NoNomina)
                if estatus_id:
                    ordenes = ordenes.filter(estatus_id=estatus_id)

            # Serializa los resultados y devuelve la respuesta
            serializer = EncabezadoOrdenSalidaSerializer(ordenes, many=True)
            return Responses.success(data=serializer.data)

        except CustomUser1.DoesNotExist:
            return Responses.error(data={'msg': 'El usuario no existe'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class OrdenesPorPlantasAprobador(APIView):

    def get(self, request, NoNomina):
        try:
            # Obtén las plantas asociadas al usuario
            plantas_usuario = PlantasUsuario.objects.filter(NoNomina=NoNomina, aprobador=True, is_active=True)
            plantas_ids = plantas_usuario.values_list('ClavePlanta', flat=True)
            perfil = CustomUser1.objects.get(NoNomina=NoNomina)

            # Obtener los parámetros opcionales de estatus y tipo_orden
            estatus = request.query_params.get('estatus')
            if estatus:
                estatus_id = EstatusOrdenSalida.objects.get(nombre=estatus).id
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
            ordenes = EncabezadoOrdenSalida.objects.all().order_by('-fecha_creacion')

            # Si las fechas están presentes, aplicar el filtro de rango de fechas
            if fecha_inicio and fecha_fin:
                ordenes = ordenes.filter(fecha_creacion__range=[fecha_inicio, fecha_fin])

            # Filtrado adicional basado en el perfil del usuario
            ordenes = ordenes.filter(planta__id__in=plantas_ids)
            if estatus_id:
                ordenes = ordenes.filter(estatus_id=estatus_id)


            # Serializa los resultados y devuelve la respuesta
            serializer = EncabezadoOrdenSalidaSerializer(ordenes, many=True)
            return Responses.success(data=serializer.data)

        except CustomUser1.DoesNotExist:
            return Responses.error(data={'msg': 'El usuario no existe'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})



class EstatusOrdenSalidaView(APIView):

    def get(self, request, estatus_id):
        no_nomina = request.query_params.get('NoNomina')
        plantas_ids = PlantasUsuario.objects.filter(NoNomina=no_nomina, is_active=True).values_list(
            'ClavePlanta_id', flat=True)
        encabezado_orden_salida = EncabezadoOrdenSalida.objects.filter(estatus_id=estatus_id,planta_id__in=plantas_ids).order_by('-fecha_creacion')
        serializer = EncabezadoOrdenSalidaSerializer(encabezado_orden_salida, many=True)
        return Responses.success(data=serializer.data)


class ListarEncabezadoOrdenSalida(APIView):
    def get(self, request):
        ordenes = EncabezadoOrdenSalida.objects.all()
        serializer = EncabezadoOrdenSalidaSerializer(ordenes, many=True)
        return Responses.success(data=serializer.data)


class TipoOrdenListCreateView(APIView):
    def get(self, request):
        tipos_ordenes = TipoOrden.objects.all()
        serializer = OrdenDetSerializer(tipos_ordenes, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = OrdenSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TipoOrdenDetailView(APIView):
    def get_tipo_orden(self, pk):
        try:
            return TipoOrden.objects.get(pk=pk)
        except TipoOrden.DoesNotExist:
            return None

    def get(self, request, pk):
        tipo_orden = self.get_tipo_orden(pk)
        if tipo_orden is None:
            return Responses.error(data={"error": "Tipo de orden no encontrado"}, status=404)

        serializer = OrdenSerializer(tipo_orden)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        tipo_orden = self.get_tipo_orden(pk)
        if tipo_orden is None:
            return Responses.error(data={"error": "Tipo de orden no encontrado"}, status=404)

        serializer = OrdenSerializer(tipo_orden, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors)

    def delete(self, request, pk):
        tipo_orden = self.get_tipo_orden(pk)
        planta_id = request.query_params.get('planta_id')
        if tipo_orden is None:
            return Responses.error(data={"error": "Tipo de orden no encontrado"})

        aprobadores = FlujoAprobacion.objects.filter(tipo_orden=tipo_orden, planta_id=planta_id)
        for aprobador in aprobadores:
            aprobador.activo = False
            aprobador.save()

        tipo_orden.activo = False
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class EstatusList(APIView):
    def get(self, request):
        try:
            estatus = EstatusOrdenSalida.objects.all().order_by('id')
            serializer = EstatusOrdenSalidaSerializer(estatus, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e._str_()})

    def post(self, request):
        try:
            nombre = request.data.get('nombre')
            descripcion = request.data.get('descripcion')

            estatus = EstatusOrdenSalida.objects.create(nombre=nombre, descripcion=descripcion)
            # Serializa el usuario creado para devolverlo como parte de la respuesta
            serializer = EstatusOrdenSalidaSerializer(estatus)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio'})


class EstatusDetail(APIView):
    def get_object(self, pk):
        try:
            return EstatusOrdenSalida.objects.get(pk=pk)
        except EstatusOrdenSalida.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El estatus proporcionado no existe.'})

    def put(self, request, pk):
        try:
            estatus = self.get_object(pk)

            nombre = request.data.get('nombre')
            descripcion = request.data.get('descripcion')

            estatus.nombre = nombre
            estatus.descripcion = descripcion
            estatus.save()

            serializer = EstatusOrdenSalidaSerializer(estatus)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e._str_()})

    def delete(self, request, pk):
        estatus = self.get_object(pk)
        estatus.delete()
        return Responses.deleted(status=204)


# Categoria del adjunto
class CategoriaAdjuntoList(APIView):
    def get(self, request):
        try:
            categoria = CategoriaAdjunto.objects.all().order_by('id')
            serializer = CategoriaAdjuntoSerializer(categoria, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            categoria_req = request.data.get('categoria_req')

            categoria = CategoriaAdjunto.objects.create(categoria=categoria_req)
            # Serializa el usuario creado para devolverlo como parte de la respuesta
            serializer = CategoriaAdjuntoSerializer(categoria)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': e.__str__()})


class CategoriaAdjuntoDetail(APIView):
    def get_object(self, pk):
        try:
            return CategoriaAdjunto.objects.get(pk=pk)
        except CategoriaAdjunto.DoesNotExist:
            return Responses.error(status=404, data={'message': 'La categoria proporcionado no existe.'})

    def put(self, request, pk):
        try:
            categoria = self.get_object(pk)
            nombre = request.data.get('nombre')

            categoria.nombre = nombre
            categoria.save()

            serializer = CategoriaAdjuntoSerializer(categoria)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        categoria = self.get_object(pk)
        categoria.delete()
        return Responses.deleted(status=204)


# Motivo del adjunto
class MotivosList(APIView):
    def get(self, request):
        try:
            motivo = Motivos.objects.all().order_by('motivo')
            serializer = MotivosSerializer(motivo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex':e._str_()})



    def post(self, request):
        try:
            nombre = request.data.get('motivo')
            motivo = Motivos.objects.create(motivo=nombre)
            # Serializa el usuario creado para devolverlo como parte de la respuesta
            serializer = MotivosSerializer(motivo)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': e.__str__()})


class MotivosDetail(APIView):
    def get_object(self, pk):
        try:
            return Motivos.objects.get(pk=pk)
        except Motivos.DoesNotExist:
            return Responses.error(status=404, data={'message': 'La categoria proporcionado no existe.'})

    def put(self, request, pk):
        try:
            motivo = self.get_object(pk)
            nombre = request.data.get('motivo')

            motivo.motivo = nombre
            motivo.save()

            serializer = MotivosSerializer(motivo)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        motivo = self.get_object(pk)
        motivo.delete()
        return Responses.deleted(status=204)


# Adjuntos ordenes
class AdjuntoOrdenesList(APIView):
<<<<<<< HEAD
=======

>>>>>>> embCamb
    def get(self, request):
        try:
            adjunto = AdjuntosOrdenes.objects.all().order_by('id')
            serializer = AdjuntoOrdenesSerializer(adjunto, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            folio = request.data.get('folio')
            id_motivo = request.data.get('id_motivo', None)
            id_categoria = request.data.get('id_categoria', None)
            archivos = request.FILES.getlist('archivo')  # Obtener todos los archivos
            vigilancia = request.data.get('vigilancia', False)
            rechazada = request.data.get('rechazada', False)
            Nonomina = request.data.get('Nonomina')
            cerrada = request.data.get('cerrada', False)

            try:
                motivo = MotivosAdjunto.objects.get(id=id_motivo).motivo
            except MotivosAdjunto.DoesNotExist:
                motivo = 'Cerrada'

            if vigilancia == 'true':
                vigilancia = True

            if rechazada == 'true':
                rechazada = True

            if cerrada == 'true':
                cerrada = True

            if not archivos:
                return Responses.error(data={'msg': 'Archivos no proporcionados'}, status=status.HTTP_400_BAD_REQUEST)

            # Iterar sobre cada archivo
            for archivo in archivos:
                # Generar un nuevo nombre para el archivo
                original_name, file_extension = os.path.splitext(archivo.name)
                nuevo_nombre = f"{motivo}_{original_name}{file_extension}"
                archivo_renombrado = ContentFile(archivo.read(), name=nuevo_nombre)


                if vigilancia:
                    adjunto = AdjuntosOrdenes.objects.create(folio=folio,
                                                             id_motivo_id=id_motivo,
                                                             id_categoria=id_categoria,
                                                             archivo_vigilancia=archivo_renombrado)
                elif rechazada:
                    adjunto = AdjuntosOrdenes.objects.create(folio=folio,
                                                             id_motivo_id=id_motivo,
                                                             id_categoria=id_categoria,
                                                             archivo_rechazada=archivo_renombrado)
                elif cerrada:
                    adjunto = AdjuntosOrdenes.objects.create(folio=folio,
                                                             id_motivo_id=id_motivo,
                                                             id_categoria=id_categoria,
                                                             archivo_cerrada=archivo_renombrado)
                else:
                    adjunto = AdjuntosOrdenes.objects.create(folio=folio,
                                                             id_motivo_id=id_motivo,
                                                             id_categoria=id_categoria,
                                                             archivo_orden=archivo_renombrado)

            if vigilancia and folio:
                try:
                    encabezado = EncabezadoOrdenSalida.objects.get(folio=folio)

                    if encabezado.regresa == 1:
                        encabezado.estatus_id = 7
                        log = Log_Orden.objects.create(
                            folio=folio,
                            usuario=Nonomina,
                            estatus=7
                        )
                    else:
                        encabezado.estatus_id = 4
                        log = Log_Orden.objects.create(
                            folio=folio,
                            usuario=Nonomina,
                            estatus=4
                        )
                    encabezado.save()
                except EncabezadoOrdenSalida.DoesNotExist:
                    return Responses.error(data={'error': 'El EncabezadoOrdenSalida no existe'},
                                           status=status.HTTP_400_BAD_REQUEST)

                return Responses.success(
                    data={'message': 'Embarque creado manualmente y EncabezadoOrdenSalida actualizado'},
                    status=status.HTTP_201_CREATED)

            serializer = AdjuntoOrdenesSerializer(adjunto)
            return Responses.success(data=serializer.data)

        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class AdjuntoOrdenesDetail(APIView):
<<<<<<< HEAD
=======

>>>>>>> embCamb
    def get_object(self, pk):
        try:
            return AdjuntosOrdenes.objects.get(pk=pk)
        except AdjuntosOrdenes.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El adjunto proporcionado no existe.'})

    def put(self, request, pk):
        try:
            adjunto = self.get_object(pk)

            if 'archivo' not in request.FILES:
                return Responses.error(data={"error": "No se proporcionó ningún archivo"})

            archivo_adjunto = request.FILES['archivo']
            # Eliminamos el archivo anterior si existe
            if adjunto.archivo:
                adjunto.archivo.delete(save=False)

            # Guardamos el nuevo archivo adjunto y actualizamos el campo 'archivo' en el objeto
            adjunto.archivo = archivo_adjunto
            adjunto.save()

            serializer = AdjuntoOrdenesSerializer(adjunto)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        adjunto = self.get_object(pk)
        # Eliminamos el archivo adjunto si existe
        if adjunto.archivo_orden:
            adjunto.archivo_orden.delete()

            adjunto.delete()
        return Responses.deleted(status=204)


class AsignarOrdenPlantaView(APIView):
    def post(self, request):
        serializer = OrdenPlantaSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Responses.success(data={"message": "Ordenes Asignadas Correctamente"})
        else:
            return Responses.error(data=serializer.errors)


# Vista encargada de elimar Orden segun la planta
class OrdenPlantaDeleteView(APIView):
    def delete(self, request):
        serializer = OrdenPlantaDeleteSerializer(data=request.data)
        if serializer.is_valid():
            id_planta = serializer.validated_data['id_planta']
            tipos_ordenes = serializer.validated_data['TipoOrden']
            try:
                for tipo_orden in tipos_ordenes:
                    id_tipoorden = tipo_orden['id_tipoorden']
                    OrdenPlanta.objects.filter(id_planta=id_planta, id_tipoorden=id_tipoorden).delete()
                return Responses.success(data={"message": "Registros eliminados correctamente."})
            except Exception as e:
                return Responses.error(data={"error": str(e)}, status=500)
        else:
            return Responses.error(data=serializer.errors, status=400)


# Lista de Ordenes activas por Planta
class OrdenesActivas(APIView):
    def post(self, request):
        id_planta = request.data.get('id_planta')

        if id_planta is None:
            return Responses.success({"message": "Se requiere proporcionar el ID de la planta"})

        query = """
        SELECT 
            os.id AS id,
            os.nombre AS nombre,
            CASE WHEN op.Orden IS NULL THEN 0 ELSE 1 END AS Activo
        FROM 
            OrdenSalida_tipoorden os
        LEFT JOIN (
            SELECT DISTINCT
                id_tipoorden,
                1 AS Orden
            FROM 
                OrdenSalida_ordenplanta
            WHERE 
                id_planta = %s
        ) op ON os.id = op.id_tipoorden

        ORDER BY 
            os.id;

        """

        with connection.cursor() as cursor:
            cursor.execute(query, [id_planta])
            rows = cursor.fetchall()

        tipo_ordenes = [
            {
                'id': row[0],
                'nombre': row[1],
                'Activo': bool(row[2])
            }
            for row in rows
        ]

        return Responses.success(data=tipo_ordenes)


class OrdenPlantaListView(APIView):
    def get(self, request, id_planta, *args, **kwargs):
        if id_planta is None:
            return Responses.error(data={'error': 'id_planta es requerido'}, status=400)

        try:
            # Filtrar las órdenes de la planta específica
            ordenes_planta = OrdenPlanta.objects.filter(id_planta=id_planta)

            # Obtener y ordenar todos los TipoOrden por el campo 'nombre'
            tipos_orden = TipoOrden.objects.filter(id__in=[orden.id_tipoorden for orden in ordenes_planta]).order_by(
                'nombre')

            # Crear lista para almacenar los resultados ordenados
            ordenes_planta_list = []

            # Iterar sobre cada TipoOrden ya ordenado
            for tipo_orden in tipos_orden:
                # Filtrar las órdenes de planta que correspondan al id_tipoorden actual
                ordenes = [orden for orden in ordenes_planta if orden.id_tipoorden == tipo_orden.id]

                for orden in ordenes:
                    # Obtener la planta relacionada (siempre será la misma por id_planta)
                    planta = Planta.objects.get(id=orden.id_planta)

                    # Obtener los subtipos de la orden actual
                    subtipos = SubTipoOrden.objects.filter(tipo_orden=tipo_orden, planta_id=id_planta, activo=True)

                    subtipos_list = []
                    for subtipo in subtipos:
                        subtipo_data = {
                            'id': subtipo.id,
                            'nombre': subtipo.nombre,
                            'tipo_orden': subtipo.tipo_orden.id
                        }
                        subtipos_list.append(subtipo_data)

                    orden_data = {
                        'Planta': planta.Planta,
                        'id_Planta': planta.id,
                        'clavePlanta': planta.ClavePlanta,
                        'orden': tipo_orden.nombre,
                        'id_orden': tipo_orden.id,
                        'SubTipo': subtipos_list
                    }

                    ordenes_planta_list.append(orden_data)

            return Responses.success(data={'ordenes_planta': ordenes_planta_list})

        except TipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'TipoOrden no encontrado'}, status=404)
        except Planta.DoesNotExist:
            return Responses.error(data={'error': 'Planta no encontrada'}, status=404)
        except OrdenPlanta.DoesNotExist:
            return Responses.error(data={'error': 'OrdenPlanta no encontrada'}, status=404)
        except Exception as e:
            return Responses.error(data={'error': str(e)}, status=500)

class SubtiposPorPlantaYTipoOrden(APIView):
    def get(self, request, id_planta, id_tipo_orden):
        if id_planta is None or id_tipo_orden is None:
            return Responses.error(data={'error': 'id_planta e id_tipo_orden son requeridos'}, status=400)

        try:
            # Obtener la planta y el tipo de orden
            planta = Planta.objects.get(id=id_planta)
            tipo_orden = TipoOrden.objects.get(id=id_tipo_orden)

            # Obtener los subtipos para la planta y el tipo de orden dados
            subtipos = SubTipoOrden.objects.filter(planta=planta, tipo_orden=tipo_orden, activo=True)

            # Crear una lista para almacenar los resultados
            subtipos_list = []
            for subtipo in subtipos:
                subtipo_data = {
                    'id': subtipo.id,
                    'nombre': subtipo.nombre,
                    'tipo_orden': subtipo.tipo_orden.id
                }
                subtipos_list.append(subtipo_data)

            return Responses.success(data={'subtipos': subtipos_list})

        except Planta.DoesNotExist:
            return Responses.error(data={'error': 'Planta no encontrada'}, status=404)
        except TipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'Tipo de orden no encontrado'}, status=404)
        except SubTipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'No se encontraron subtipos para la planta y tipo de orden dados'},
                                   status=404)
        except Exception as e:
            return Responses.error(data={'error': str(e)}, status=500)


class SubTipoOrdenListView(APIView):
    def get(self, request):
        subtipos = SubTipoOrden.objects.filter(activo=True)
        serializer = SubTipoOrdenSerializer(subtipos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        tipo_orden_id = request.data.get('tipo_orden')
        planta_id = request.data.get('planta')
        nombre = request.data.get('nombre')

        if not tipo_orden_id or not planta_id or not nombre:
            return Responses.error(data={'error': 'tipo_orden, planta y nombre son campos requeridos'})

        try:
            tipo_orden = TipoOrden.objects.get(id=tipo_orden_id)
            planta = Planta.objects.get(id=planta_id)
        except TipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'TipoOrden no encontrado'}, status=404)
        except Planta.DoesNotExist:
            return Responses.error(data={'error': 'Planta no encontrada'}, status=404)

        try:
            # Verificar si ya existe un registro con la misma planta y nombre
            existing_subtipo_orden = SubTipoOrden.objects.get(nombre=nombre, tipo_orden=tipo_orden, planta=planta, activo=True)
            return Responses.error(data={'error': 'Ya existe un registro con el mismo nombre y planta'}, status=400)
        except ObjectDoesNotExist:
            # Si no existe, crear y guardar el nuevo registro
            subtipo_orden = SubTipoOrden(nombre=nombre, tipo_orden=tipo_orden, planta=planta, activo=True)
            subtipo_orden.save()
            serializer = SubTipoOrdenSerializer(subtipo_orden)
            return Responses.success(data=serializer.data, status=201)

    def delete(self, request):
        # Obtener el ID del subtipo de orden a eliminar
        subtipo_orden_id = request.data.get('subtipo_orden_id')

        if not subtipo_orden_id:
            return Responses.error(data={'error': 'subtipo_orden_id es un campo requerido'})

        try:
            # Buscar el subtipo de orden por su ID y eliminarlo
            subtipo_orden = SubTipoOrden.objects.get(pk=subtipo_orden_id, activo=True)
            subtipo_orden.activo = False
            subtipo_orden.save()
            return Responses.success(data={}, status=204)
        except SubTipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'SubTipoOrden no encontrada'}, status=404)


class SubTipoOrdenDetailView(APIView):
    def get_object(self, pk):
        try:
            return SubTipoOrden.objects.get(pk=pk, activo=True)
        except SubTipoOrden.DoesNotExist:
            raise Http404

    def delete(self, request, pk):
        subtipo_orden = self.get_object(pk)
        try:

            clave_req = ClaveRequerimiento.objects.filter(SubTipoOrden_id=pk)

            # Verifica si se encontraron registros
            if clave_req.exists():
                updated_count = clave_req.update(activo=False)
                subtipo_orden.activo = False
                subtipo_orden.save()
                return Responses.success(data={'message': f'Se han desactivado {updated_count} claves requerimientos'})
            elif not clave_req.exists():
                subtipo_orden.activo = False
                subtipo_orden.save()
            else:
                # Si no se encontraron registros, devuelve un mensaje indicando esto
                return Responses.success(data={'message': 'No se encontraron registros para el SubTipoOrden_id proporcionado'})

            return Responses.success(data={'message': 'SubTipoOrden eliminado correctamente'})
        except Exception as e:
            return Responses.error(data={'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# Nuevos catalogos

class ProveedorList(APIView):
    def get(self, request):
        proveedores = Proveedor.objects.filter(is_active=True)
        serializer = ProveedorSerializer(proveedores, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = ProveedorSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=201)
        else:
            if 'rfc_proveedor' in serializer.errors and 'unique' in str(serializer.errors['rfc_proveedor']):
                return Responses.error(
                    data={'detail': 'El RFC ingresado ya se encuentra registrado.'},
                    status=409
                )
            # Si hay otros errores de validación
            return Responses.error(data=serializer.errors,status=400)

class ProveedorDetail(APIView):
    def get_object(self, pk):
        try:
            return Proveedor.objects.get(pk=pk)
        except Proveedor.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        proveedor = self.get_object(pk)
        serializer = ProveedorSerializer(proveedor)
        return Responses.success(data=serializer.data)

    # @csrf_exempt
    def put(self, request, pk):
        proveedor = self.get_object(pk)
        serializer = ProveedorSerializer(proveedor, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.updated(data=serializer.data)
        else:
            # Verifica si el error es debido a un RFC duplicado
            if 'rfc_proveedor' in serializer.errors and 'unique' in str(serializer.errors['rfc_proveedor']):
                return Responses.error(
                    data={'detail': 'El RFC ingresado ya se encuentra registrado.'},
                    status=409
                )
            return Responses.error(data=serializer.errors,status=400)
    def delete(self, request, pk):
        proveedor = self.get_object(pk)
        proveedor.is_active=False
        proveedor.save()
        # proveedor.delete()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class TransportistaList(APIView):
    def get(self, request):
        transportistas = Transportista.objects.filter(is_active=True)
        serializer = TransportistaSerializer(transportistas, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = TransportistaSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        else:
            if 'rfc' in serializer.errors and 'unique' in str(serializer.errors['rfc']):
                return Responses.error(
                    data={'detail': 'El RFC ingresado ya se encuentra registrado.'},
                    status=409
                )
            # Si hay otros errores de validación
            return Responses.error(data=serializer.errors,status=400)


class TransportistaDetail(APIView):
    def get_object(self, pk):
        try:
            return Transportista.objects.get(pk=pk)
        except Transportista.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        transportista = self.get_object(pk)
        serializer = TransportistaSerializer(transportista)
        return Responses.success(serializer.data)

    def put(self, request, pk):
        transportista = self.get_object(pk)
        serializer = TransportistaSerializer(transportista, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        else:
            if 'rfc' in serializer.errors and 'unique' in str(serializer.errors['rfc']):
                return Responses.error(
                    data={'detail': 'El RFC ingresado ya se encuentra registrado.'},
                    status=409
                )
            # Si hay otros errores de validación
            return Responses.error(data=serializer.errors,status = 400)

    def delete(self, request, pk):
        transportista = self.get_object(pk)
        transportista.is_active = False
        transportista.save()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class SelloList(APIView):
    def get(self, request):
        sellos = Sello.objects.all()
        serializer = SelloSerializer(sellos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = SelloSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SelloDetail(APIView):
    def get_object(self, pk):
        try:
            return Sello.objects.get(pk=pk)
        except Sello.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        sello = self.get_object(pk)
        serializer = SelloSerializer(sello)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        sello = self.get_object(pk)
        serializer = SelloSerializer(sello, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        sello = self.get_object(pk)
        sello.is_active = False
        sello.save()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class ClaveRequerimientoList(APIView):
    def get(self, request):
        requerimientos = ClaveRequerimiento.objects.filter(activo=True)
        serializer = ClaveRequerimientoSerializer(requerimientos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = ClaveRequerimientoSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ClaveRequerimientoDetail(APIView):
    def get_object(self, pk):
        try:
            return ClaveRequerimiento.objects.get(pk=pk)
        except ClaveRequerimiento.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        requerimiento = self.get_object(pk)
        serializer = ClaveRequerimientoSerializer(requerimiento)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        requerimiento = self.get_object(pk)
        serializer = ClaveRequerimientoSerializer(requerimiento, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        requerimiento = self.get_object(pk)
        requerimiento.activo = False
        requerimiento.save()
        return Responses.success(data=status.HTTP_204_NO_CONTENT)


class ImagenesAplicativoList(APIView):
<<<<<<< HEAD
=======

>>>>>>> embCamb
    def get(self, request):
        imagenes = ImagenesAplicativo.objects.all()
        serializer = ImagenesAplicativoSerializer(imagenes, many=True)
        return Responses.success(data=serializer.data)


class EnviarCorreoAprobadores(APIView):
<<<<<<< HEAD
=======

>>>>>>> embCamb
    def post(self, request):
        try:
            # Obtener los datos del request
            folio = request.data.get('folio')

            # Obtener datos de la orden
            get_orden = EncabezadoOrdenSalida.objects.get(folio=folio)
            get_proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor) if get_orden.cliente_proveedor else None
            detalles_orden = DetalleOrdenSalida.objects.filter(folio=folio)

            # Obtener información adicional de la orden
            get_tipo_orden = TipoOrden.objects.get(id=get_orden.tipo_orden.id)
            get_planta = Planta.objects.get(id=get_orden.planta.id)
            get_user = CustomUser1.objects.get(NoNomina=get_orden.usuario_creacion, is_active=True)
            get_estatus = EstatusOrdenSalida.objects.get(id=get_orden.estatus.id)
            nombre = get_user.name

            project_base_directory = settings.BASE_DIR
            directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Orden')

            # Obtener el monto total de la orden
            total = sum(detalle.cantidad * detalle.Costo_Material for detalle in detalles_orden)

            # Obtener los aprobadores que siempre aprueban (sin importar el monto)
            flujo_general = FlujoAprobacion.objects.filter(
                Q(monto__isnull=True),
                planta_id=get_orden.planta.id,
                tipo_orden_id=get_orden.tipo_orden.id,
                activo=True
            )

            # Obtener los aprobadores basados en el monto
            flujo_monto = FlujoAprobacion.objects.filter(
                monto__lt=total,
                planta_id=get_orden.planta.id,
                tipo_orden_id=get_orden.tipo_orden.id,
                activo=True
            )

            # Combinamos ambos flujos y los ordenamos por nivel de aprobación
            flujo_aprobacion = list(flujo_general) + list(flujo_monto)
            flujo_aprobacion = sorted(flujo_aprobacion, key=lambda x: x.nivel_aprobacion)
            perfil_ids = flujo_general.values_list('perfil_id', flat=True) | flujo_monto.values_list('perfil_id', flat=True)
            perfil_nombres = flujo_general.values_list('perfil__nombre', flat=True) | flujo_monto.values_list('perfil__nombre',flat=True)

            # Si no hay aprobadores en el flujo, retornar error
            if not flujo_aprobacion:
                return Responses.error(data={'Favor de agregar aprobadores para esta orden de salida.'}, status=400)

            correos_aprobadores = []
            siguiente_aprobador_encontrado = False

            # Registrar todos los aprobadores en OrdenesDetalleFlujoAprobacion
            for item in flujo_aprobacion:
                # Obtener los usuarios aprobadores para este nivel
                usuarios = CustomUser1.objects.filter(perfil_id__in=perfil_ids, is_active=True).exclude(
                    NoNomina=get_orden.usuario_creacion)

                x = PlantasUsuario.objects.filter(NoNomina__in=usuarios.values_list('NoNomina'),ClavePlanta=get_planta, aprobador=True).count() == flujo_aprobacion.__len__()
                # Obtener perfiles o perfil faltantes
                perfiles_faltantes = PlantasUsuario.objects.filter(NoNomina__in=usuarios.values_list('NoNomina'),ClavePlanta=get_planta, aprobador=True).values_list('NoNomina', flat=True)
                perfiles_faltantes_list = set(CustomUser1.objects.filter(NoNomina__in=perfiles_faltantes).values_list('perfil__nombre', flat=True))
                flujo_list_perfiles = set(perfil_nombres)

                faltantes = flujo_list_perfiles - perfiles_faltantes_list

                if not faltantes:
                    usuarios = CustomUser1.objects.filter(perfil_id=item.perfil.id, is_active=True).exclude(
                        NoNomina=get_orden.usuario_creacion)
                    for usuario in usuarios:
                        if PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina, ClavePlanta=get_planta,
                                                         aprobador=True).exists():
                            aprobador = CustomUser1.objects.get(NoNomina=usuario.NoNomina, perfil_id=item.perfil.id,
                                                                is_active=True)

                            # Crear Detalle de flujo si no existe
                            detalle_flujo, created = OrdenesDetalleFlujoAprobacion.objects.get_or_create(
                                folio=folio,
                                orden=get_orden,
                                perfil_aprobador_id=aprobador.perfil.id,
                                aprobador_id=aprobador.id,
                                aprobado=2,  # Estado inicial no aprobado
                                planta=get_planta,
                                id_flujo=item.id
                            )

                            # Si no hemos encontrado al siguiente aprobador, buscarlo y agregar su correo
                            if not siguiente_aprobador_encontrado:
                                nivel_ya_aprobado = OrdenesDetalleFlujoAprobacion.objects.filter(
                                    folio=folio,
                                    id_flujo=item.id,
                                    aprobado=1  # Estado de aprobado
                                ).exists()

                                if not nivel_ya_aprobado:
                                    nombre_aprobador = f"{aprobador.name}"
                                    aprobador_data = {'email': aprobador.email, 'nombre_aprobador': nombre_aprobador,
                                                      'id_detalle_flujo': detalle_flujo.id}
                                    correos_aprobadores.append(aprobador_data)
                                    siguiente_aprobador_encontrado = True
                else:
                    if faltantes.__len__() == 1:
                        perfil_faltante = next(iter(faltantes))
                        return Responses.error(data={f'No existe un aprobador con el perfil: {perfil_faltante}.'}, status=400)
                    else:
                        # Múltiples perfiles faltantes
                        perfiles_faltantes = ", ".join(faltantes)  # Unir los perfiles en una cadena
                        return Responses.error(
                            data={f'No existen aprobadores con los siguientes perfiles: {perfiles_faltantes}.'},
                            status=400)

            if get_orden.cargo:
                cargo = 'Si'
            else:
                cargo = 'No'

            if get_orden.regresa:
                regresa = 'Si'
            else:
                regresa = 'No'

            if get_proveedor:
                proveedor = get_proveedor.razon_social if get_proveedor.razon_social else ''
            else:
                proveedor = None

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
            if correos_aprobadores:
                destinatario = correos_aprobadores[0]  # Solo el primer aprobador del siguiente nivel
                asunto = 'Orden de salida generada - ' + folio
                mensaje_html = render_to_string('correo_template.html', {
                    'folio': folio,
                    'tipo_orden': get_tipo_orden.nombre,
                    'clave_requerimiento': ClaveRequerimiento.objects.get(id=get_orden.clave_requerimiento).Nombre if get_orden.clave_requerimiento else "No",
                    'planta': get_planta.Planta,
                    'cliente_proveedor': proveedor,
                    'Planta_Destino': interplanta,
                    'rfc_proveedor': get_orden.rfc_proveedor,
                    'monto': total,
                    'cargo': cargo,
                    'fecha_orden_salida': get_orden.fecha_orden_salida,
                    'regresa': regresa,
                    'fecha_regreso': get_orden.fecha_regreso,
                    'solicitante': nombre,
                    'estatus': get_estatus.nombre,
                    'aprobador': destinatario.get('nombre_aprobador'),
                    'id_detalle_flujo': destinatario.get('id_detalle_flujo'),
                    'detalles_orden': detalles_orden
                })
                mensaje_texto = strip_tags(mensaje_html)

                send_mail_with_attachments(asunto, mensaje_texto, 'notificaciones@questum.com',
                                           [destinatario.get('email').strip()], html_message=mensaje_html,
                                           attachments=attachments)
            else:

                return Responses.error(message='No Existe Usuarios Aprobadores, Favor de asignar Aprobador', status=400)

            return Responses.success()
        except Exception as e:
            return Responses.error(data={f"Error en el servicio: {str(e)}"}, status=500)



def send_mail_with_attachments(subject, message, from_email, recipient_list, html_message=None, attachments=None):
    email = EmailMessage(subject, message, from_email, recipient_list)
    if html_message:
        email.content_subtype = 'html'
        email.body = html_message

    if attachments:
        for attachment in attachments:
            mime_type, _ = mimetypes.guess_type(attachment)
            mime_type = mime_type if mime_type else 'application/octet-stream'
            with open(attachment, 'rb') as f:
                email.attach(os.path.basename(attachment), f.read(), mime_type)

    email.send()


class VistaConteoOrdenesAPIView(APIView):
    def get(self, request, *args, **kwargs):
        try:
            # Obtener el NoNomina de los parámetros de la consulta
            no_nomina = request.query_params.get('NoNomina')

            if not no_nomina:
                return Responses.error(message='NoNomina es requerido.', status=400)

            # Obtener las fechas de inicio y fin de los parámetros de la consulta
            fecha_inicio = request.query_params.get('fecha_inicio')
            fecha_fin = request.query_params.get('fecha_fin')

            # Si no se proporcionan las fechas, usar valores predeterminados
            if not fecha_inicio:
                # Primer día del mes actual
                fecha_inicio = now().replace(day=1).strftime('%Y-%m-%d')

            if not fecha_fin:
                # Fecha y hora actuales
                fecha_fin = now().strftime('%Y-%m-%d')

            try:
                # Convertir las fechas a objetos datetime
                fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d') + timedelta(days=1) - timedelta(seconds=1)  # Incluir todo el día

                # Hacer las fechas conscientes de la zona horaria si es necesario (por ejemplo, UTC)
                fecha_inicio = make_aware(fecha_inicio)
                fecha_fin = make_aware(fecha_fin)
            except ValueError:
                return Responses.error(message='Formato de fecha inválido. Use YYYY-MM-DD.', status=400)


            # Obtener las plantas asociadas al NoNomina que están activas
            plantas_ids = PlantasUsuario.objects.filter(NoNomina=no_nomina, is_active=True).values_list(
                'ClavePlanta_id', flat=True)

            # Verificar si se encontraron plantas asociadas
            if not plantas_ids:
                return Responses.error(message='No se encontraron plantas asociadas al NoNomina proporcionado.',
                                       status=404)

            # Filtrar las órdenes basadas en las plantas obtenidas y el rango de fechas
            conteo_ordenes = EncabezadoOrdenSalida.objects.filter(
                planta_id__in=plantas_ids,
                usuario_creacion=no_nomina,
                fecha_creacion__range=(fecha_inicio, fecha_fin)
            )

            # Agrupar y contar las órdenes por planta y estatus
            conteo_ordenes_agrupado = conteo_ordenes.values('planta_id', 'estatus_id').annotate(cantidad=Count('id'))

            # Crear una lista con los resultados
            resultados = []
            for item in conteo_ordenes_agrupado:
                planta = Planta.objects.get(id=item['planta_id'])
                estatus = EstatusOrdenSalida.objects.get(id=item['estatus_id'])
                resultados.append({
                    'planta_id': planta.id,
                    'Planta': planta.Planta,  # Asumiendo que Planta tiene un campo 'Planta' que contiene su nombre
                    'estatus_id': item['estatus_id'],
                    'Estatus': estatus.nombre,  # Asumiendo que EstatusOrdenSalida tiene un campo 'nombre'
                    'cantidad': item['cantidad'],
                })

            # Devolver los datos en la respuesta
            return Responses.success(data=resultados)

        except Exception as e:
            return Responses.error(message=str(e), status=500)



class OrdenesDetalleFlujoAprobacionList(APIView):

    def get(self, request):
        try:
            # Obtener el query parameter
            folio = request.query_params.get('folio')
            # Filtrar los detalles de la orden de salida si se proporciona el parámetro de folio
            if folio:
                detalles = OrdenesDetalleFlujoAprobacion.objects.filter(folio=folio).order_by('id')
            else:
                detalles = OrdenesDetalleFlujoAprobacion.objects.all().order_by('id')

            serializer = OrdenesDetalleFlujoAprobacionSerializer(detalles, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            serializer = OrdenesDetalleFlujoAprobacionSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Responses.success(data=serializer.data, status=201)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def put(self, request):
        try:
            flujo_id = request.data.get('flujo_id')
            flujo_detalle = request.data.get('flujo_id_detalle')
            folio = request.data.get('folio_orden')

            flujo = FlujoAprobacion.objects.filter(id=flujo_id)
            get_orden = EncabezadoOrdenSalida.objects.get(folio=folio)
            get_planta = Planta.objects.get(id=get_orden.planta.id)

            project_base_directory = settings.BASE_DIR
            directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Orden')


            aprobador = None

            for item in flujo:
                # Obtener el usuario por el perfil y filtrar por planta
                usuarios = CustomUser1.objects.filter(perfil_id=item.perfil.id, is_active=True).exclude(
                    NoNomina=get_orden.usuario_creacion)
                # recorrer y obtener el usuaorio
                for usuario in usuarios:
                    if PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina, ClavePlanta=get_planta,
                                                     aprobador=True).exists():
                        aprobador = CustomUser1.objects.get(NoNomina=usuario.NoNomina, perfil_id=item.perfil.id,
                                                            is_active=True)

                        # Crear Detalle
                        detalle_flujo = OrdenesDetalleFlujoAprobacion.objects.get(id=flujo_detalle)
                        detalle_flujo.aprobador = aprobador
                        detalle_flujo.aprobado = 2
                        detalle_flujo.save()

            detalle = OrdenesDetalleFlujoAprobacion.objects.get(id=flujo_detalle)

            total = 0
            for detalle1 in DetalleOrdenSalida.objects.filter(folio=folio):
                total = total + (detalle1.cantidad * detalle1.Costo_Material)

            cargo = None
            if detalle.orden.cargo:
                cargo = 'Si'
            else:
                cargo = 'No'

            regresa = None
            if detalle.orden.regresa:
                regresa = 'Si'
            else:
                regresa = 'No'

            get_user = CustomUser1.objects.get(NoNomina=detalle.orden.usuario_creacion)
            nombre = get_user.name
            detalles_orden = DetalleOrdenSalida.objects.filter(folio=detalle.folio)

            # try:
            #     proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor)
            # except ObjectDoesNotExist:
            #     proveedor = None

            interplanta = None
            if get_orden.cliente_proveedor is not None:
                proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor).razon_social
            else:
                proveedor = None
                interplanta = Planta.objects.get(id=get_orden.id_plantadestino).Planta

            # Obtener archivos adjuntos

            attachments = []
            if os.path.exists(directory_path) and os.path.isdir(directory_path):
                for filename in os.listdir(directory_path):
                    file_path = os.path.join(directory_path, filename)
                    if os.path.isfile(file_path):
                        attachments.append(file_path)
            else:
                print(f"La ruta especificada no existe o no es un directorio: {directory_path}")

            asunto = 'Orden de salida generada - ' + detalle.folio
            mensaje_html = render_to_string('correo_template.html', {
                'folio': detalle.folio,
                'tipo_orden': detalle.orden.tipo_orden.nombre,
                # 'clave_requerimiento': detalle.orden.clave_requerimiento,
                'clave_requerimiento': ClaveRequerimiento.objects.get(id=detalle.orden.clave_requerimiento).Nombre if detalle.orden.clave_requerimiento else "No",
                'planta': detalle.orden.planta.Planta,
                'cliente_proveedor':  proveedor,
                'Planta_Destino': interplanta,
                'monto': total,
                'cargo': cargo,
                'fecha_orden_salida': detalle.orden.fecha_orden_salida,
                'regresa': regresa,
                'fecha_regreso': detalle.orden.fecha_regreso,
                'solicitante': nombre,
                'estatus': detalle.orden.estatus.nombre,
                'aprobador': aprobador.name,
                'id_detalle_flujo': detalle.id,
                'detalles_orden': detalles_orden
            })

            mensaje_texto = strip_tags(mensaje_html)

            send_mail_with_attachments(asunto, mensaje_texto, 'notificaciones@questum.com',
                                       [aprobador.email.strip()], html_message=mensaje_html, attachments=attachments)

            return Responses.updated()
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class OrdenesDetalleFlujoAprobacionDetail(APIView):
    def get_object(self, pk):
        try:
            return OrdenesDetalleFlujoAprobacion.objects.get(pk=pk)
        except OrdenesDetalleFlujoAprobacion.DoesNotExist:
            return Responses.error('Data', {'msg': 'No existe el id proporcionado'})

    def get(self, request, pk):
        try:
            detalle = self.get_object(pk)
            serializer = OrdenesDetalleFlujoAprobacionSerializer(detalle)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def put(self, request, pk):
        try:
            detalle = self.get_object(pk)
            serializer = OrdenesDetalleFlujoAprobacionSerializer(detalle, data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Responses.updated(serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        try:
            detalle = self.get_object(pk)
            detalle.delete()
            return Responses.deleted(status=204)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class SubOrdeneesView(APIView):
    def get(self, request, id_planta, *args, **kwargs):

        if id_planta is None:
            return Responses.error(data={'error': 'id_planta es requerido'}, status=400)

        try:
            # Obtener las sub órdenes de la planta
            SubTipo_Orden = SubTipoOrden.objects.filter(planta_id=id_planta, activo=True)

            # Crear una lista para almacenar los resultados
            SubTipo_Orden_planta = []

            # Iterar sobre cada orden para obtener los detalles adicionales
            for Subtipo in SubTipo_Orden:
                suborden = {
                    'id_suborden': Subtipo.id,
                    'suborden': Subtipo.nombre,
                    'ClaveRequerimiento': []  # ClaveRequerimiento.objects.filter(SubTipoOrden_id=Subtipo.id)

                }

                for clave in ClaveRequerimiento.objects.filter(SubTipoOrden_id=Subtipo.id, activo=True):
                    clave_requerimiento_obj = {
                        'id': clave.id,
                        'Nombre': clave.Nombre
                    }
                    suborden['ClaveRequerimiento'].append(clave_requerimiento_obj)

                SubTipo_Orden_planta.append(suborden)

            return Responses.success(data=SubTipo_Orden_planta)

        except TipoOrden.DoesNotExist:
            return Responses.error(data={'error': 'TipoOrden no encontrado'}, status=404)
        except Planta.DoesNotExist:
            return Responses.error(data={'error': 'Planta no encontrada'}, status=404)
        except OrdenPlanta.DoesNotExist:
            return Responses.error(data={'error': 'OrdenPlanta no encontrada'}, status=404)
        except Exception as e:
            return Responses.error(data={'error': str(e)}, status=500)


class NotificacionRetornoMaterial(APIView):
    def post(self, request):
        try:
            # Obtener los datos del request
            folio_orden = request.data.get('folio')
            id_detalle = request.data.get('id_detalle')
            cantidad_regresa = request.data.get('cantidad_regresa')

            get_orden_salida = EncabezadoOrdenSalida.objects.get(folio=folio_orden)
            get_detalle_salida = DetalleOrdenSalida.objects.filter(id=id_detalle)

            get_usuario = CustomUser1.objects.get(NoNomina=get_orden_salida.usuario_creacion, is_active=True)
            total = 0

            project_base_directory = settings.BASE_DIR
            directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio_orden, 'Orden')

            for detalle in DetalleOrdenSalida.objects.filter(folio=folio_orden):
                total = total + (detalle.cantidad * detalle.Costo_Material)

            cargo = None
            if get_orden_salida.cargo:
                cargo = 'Si'
            else:
                cargo = 'No'

            regresa = None
            if get_orden_salida.regresa:
                regresa = 'Si'
            else:
                regresa = 'No'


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
            if get_orden_salida.cliente_proveedor is not None:
                proveedor = Proveedor.objects.get(id=get_orden_salida.cliente_proveedor).razon_social
            else:
                proveedor = None
                interplanta = Planta.objects.get(id=get_orden_salida.id_plantadestino).Planta

            # Enviar el correo electrónico
            asunto = 'Se ha retornado el sigueinte item de la orden ' + folio_orden
            # Renderizar el template HTML
            mensaje_html = render_to_string('Detalle_Orden', {
                'folio': folio_orden,
                'tipo_orden': get_orden_salida.tipo_orden.nombre,
                'clave_requerimiento': get_orden_salida.clave_requerimiento,
                'planta': get_orden_salida.planta.Planta,
                'cliente_proveedor': proveedor,
                'Planta_Destino': interplanta,
                'monto': total,
                'cargo': cargo,
                'fecha_orden_salida': get_orden_salida.fecha_orden_salida,
                'regresa': regresa,
                'fecha_regreso': get_orden_salida.fecha_regreso,
                'solicitante': get_usuario.name,
                'estatus': get_orden_salida.estatus.nombre,
                'item_orden': get_detalle_salida,
                'cantidad_regresa': cantidad_regresa
            })
            mensaje_texto = strip_tags(mensaje_html)
            send_mail(asunto, mensaje_texto, 'notificaciones@questum.com',
                      [get_usuario.email], html_message=mensaje_html)
            return Responses.success()
        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)


class AdjuntosPorOrden(APIView):
    def get(self, request, folio):
        adjunto = AdjuntosOrdenes.objects.filter(folio=folio)

        serializer = AdjuntoOrdenesSerializer(adjunto, many=True)
        return Responses.success(data=serializer.data)


class FileView(APIView):
    def get(self, request, *args, **kwargs):
        # Obtener los parámetros de consulta
        folio = request.query_params.get('folio')
        filename = request.query_params.get('filename')
        tipo = request.query_params.get('tipo')
        project_base_directory = settings.BASE_DIR

        if tipo == 'logo':

             file_path = os.path.join(project_base_directory, 'OrdenSalida', 'static', 'QUES_Firma_fondo_blanco_rgb-01.png')

        else:
        # Verificar que ambos parámetros estén presentes
            if not folio or not filename:
                return Responses.error(data={"error": "Folio y nombre del archivo son requeridos."},
                                       status=status.HTTP_400_BAD_REQUEST)

            # Define la ruta base donde se encuentran los archivos

            # Primera ruta de búsqueda
            file_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, tipo, filename)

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


class ReenvioCorreoFlujoAprobacion(APIView):
    def post(self, request):
        try:
            folio = request.data.get('folio')

            get_orden = EncabezadoOrdenSalida.objects.get(folio=folio)
            if get_orden.cliente_proveedor is None:
                get_proveedor = None
            else:
                get_proveedor = Proveedor.objects.get(id=get_orden.cliente_proveedor)

            detalles_orden = DetalleOrdenSalida.objects.filter(folio=folio)
            correos_aprobadores = []
            cargo = None
            regresa = None

            # Correo
            get_tipo_orden = TipoOrden.objects.get(id=get_orden.tipo_orden.id)
            get_planta = Planta.objects.get(id=get_orden.planta.id)
            get_user = CustomUser1.objects.get(NoNomina=get_orden.usuario_creacion, is_active=True)
            get_estatus = EstatusOrdenSalida.objects.get(id=get_orden.estatus.id)
            nombre = get_user.name

            project_base_directory = settings.BASE_DIR
            directory_path = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Orden')
            monto = 0
            clave_requerimiento = ''

            if get_orden.monto is None:
                monto = 0
            if get_orden.clave_requerimiento is None:
                clave_requerimiento = ''

            flujo = FlujoAprobacion.objects.filter(
                Q(monto__isnull=True) | Q(monto__lt=monto),
                planta_id=get_orden.planta.id,
                tipo_orden_id=get_orden.tipo_orden.id,
                activo=True
            )

            # Variables para el primer aprobador
            primer_aprobador = None
            primer_aprobador_data = None

            for item in flujo:
                usuarios = CustomUser1.objects.filter(perfil_id=item.perfil.id, is_active=True).exclude(
                    NoNomina=get_orden.usuario_creacion)
                for usuario in usuarios:
                    if PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina,
                                                     ClavePlanta=get_planta,
                                                     aprobador=True,
                                                     is_active=True).exists():
                        aprobador = CustomUser1.objects.filter(NoNomina=usuario.NoNomina, perfil_id=item.perfil.id,
                                                              is_active=True).first()

                        if aprobador:
                            detalle_flujo, created = OrdenesDetalleFlujoAprobacion.objects.get_or_create(
                                folio=folio,
                                orden=get_orden,
                                perfil_aprobador_id=aprobador.perfil.id,
                                defaults={'aprobador_id': aprobador.id, 'aprobado': 2}
                            )

                            if not created:
                                detalle_flujo.aprobador_id = aprobador.id
                                detalle_flujo.aprobado = 2  # Cambiar estatus a pendiente (2)
                                detalle_flujo.save()

                            if primer_aprobador is None:
                                primer_aprobador = aprobador
                                primer_aprobador_data = {
                                    'email': aprobador.email,
                                    'nombre_aprobador': aprobador.name,
                                    'id_detalle_flujo': detalle_flujo.id
                                }

                # Continuar con los siguientes usuarios para cambiar el estatus a pendiente (2)
                for usuario in usuarios:
                    if PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina,
                                                     ClavePlanta=get_planta,
                                                     aprobador=True,
                                                     is_active=True).exists():
                        aprobador = CustomUser1.objects.filter(NoNomina=usuario.NoNomina, perfil_id=item.perfil.id,
                                                              is_active=True).first()

                        if aprobador:
                            detalle_flujo, created = OrdenesDetalleFlujoAprobacion.objects.get_or_create(
                                folio=folio,
                                orden=get_orden,
                                perfil_aprobador_id=aprobador.perfil.id,
                                defaults={'aprobador_id': aprobador.id, 'aprobado': 2}
                            )

                            if not created:
                                detalle_flujo.aprobador_id = aprobador.id
                                detalle_flujo.aprobado = 2  # Cambiar estatus a pendiente (2)
                                detalle_flujo.save()

            if get_orden.cargo:
                cargo = 'Si'
            else:
                cargo = 'No'

            if get_orden.regresa:
                regresa = 'Si'
            else:
                regresa = 'No'

            if get_proveedor:
                proveedor = get_proveedor.razon_social if get_proveedor.razon_social else ''
            else:
                proveedor = None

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

            # Enviar el correo electrónico
            asunto = 'Orden de salida generada ' + folio
            if primer_aprobador_data:
                destinatario = primer_aprobador_data
                mensaje_html = render_to_string('correo_template.html', {
                    'folio': folio,
                    'tipo_orden': get_tipo_orden.nombre,
                    'clave_requerimiento': ClaveRequerimiento.objects.get(id=get_orden.clave_requerimiento).Nombre if get_orden.clave_requerimiento else "No",
                    'planta': get_planta.Planta,
                    'cliente_proveedor': proveedor,
                    'Planta_Destino': interplanta,
                    'rfc_proveedor': get_orden.rfc_proveedor,
                    'monto': monto,
                    'cargo': cargo,
                    'fecha_orden_salida': get_orden.fecha_orden_salida,
                    'regresa': regresa,
                    'fecha_regreso': get_orden.fecha_regreso,
                    'solicitante': nombre,
                    'estatus': get_estatus.nombre,
                    'aprobador': destinatario.get('nombre_aprobador'),
                    'id_detalle_flujo': destinatario.get('id_detalle_flujo'),
                    'detalles_orden': detalles_orden
                })
                mensaje_texto = strip_tags(mensaje_html)
                send_mail_with_attachments(asunto, mensaje_texto, 'notificaciones@questum.com',
                                           [destinatario.get('email').strip()], html_message=mensaje_html,
                                           attachments=attachments)

            else :
                return Responses.error(message='No Existe Usuarios Aprobadores, Favor de asignar Aprobador', status=400)

            return Responses.success()
        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)



class Log_OrdenListCreateAPIView(APIView):
    queryset = Log_Orden.objects.all()
    serializer_class = Log_OrdenSerializer


class Log_OrdenDetailUpdateDeleteAPIView(APIView):
    queryset = Log_Orden.objects.all()
    serializer_class = Log_OrdenSerializer


class MotivosAdjuntoList(APIView):
    def get(self, request):
        motivos = MotivosAdjunto.objects.all()
        serializer = MotivosAdjuntoSerializer(motivos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = MotivosAdjuntoSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MotivosAdjuntoDetail(APIView):
    def get_object(self, pk):
        try:
            return MotivosAdjunto.objects.get(pk=pk)
        except MotivosAdjunto.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        motivo = self.get_object(pk)
        serializer = MotivosAdjuntoSerializer(motivo)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        motivo = self.get_object(pk)
        serializer = MotivosAdjuntoSerializer(motivo, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.updated(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        motivo = self.get_object(pk)
        motivo.delete()
        return Responses.deleted(status=status.HTTP_204_NO_CONTENT)