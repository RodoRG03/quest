import os
import mimetypes
from datetime import datetime, timedelta
import cx_Oracle
import requests
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q, OuterRef, Subquery
from django.http import Http404, StreamingHttpResponse, FileResponse, HttpResponse
from odbc import progError
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from OrdenSalida.models import EncabezadoOrdenSalida, Transportista, Sello, EstatusOrdenSalida, Log_Orden
from OrdenSalida.views import send_mail_with_attachments
from usuario.models import Planta, CustomUser1, PlantasUsuario
from .models import Embarques, TransportistaEmbarques, TamanoUnidades, Empaque, Incoterm, DocumentosClientes, \
    ClienteContenedores, FacturacionEmpaque, EstandarPack, Proveedor, Clientes, Procesos, CertificadoOrigen, Documento, \
    EncabezadoEmbarque, ItemQR, DetalleEmbarque, EstatusEmbarques, InformacionDocumentos, Fotografia, MotivosFotografia, \
    CatalogoLeyenda
from utils.responses import Responses
from .serializer import EmbarqueSerializer, TransportistaSerializer, TamanoUnidadSerializer, EmpaqueSerializer, \
    IncotermSerializer, DocumentosClientesSerializer, ClientesContenedoresSerializer, FacturacionEmpaqueSerializer, \
    EstandarPackSerializer, ProveedorSerializer, ClientesSerializer, ProcesosSerializer, CertificadoOrigenSerializer, \
    DocumentoSerializer, EncabezadoEmbarqueSerializer, ItemQRSerializer, DetalleEmbarqueSerializer, \
    InfomarcionDocumentosSerializer, FotografiaSerializer, MotivosFotografiaSerializer, CatalogoLeyendaSerializer
from django.http import JsonResponse
import logging
from django.utils import timezone as timezone2
from zoneinfo import ZoneInfo
import openpyxl
from openpyxl.cell import MergedCell
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.styles import Border, Side
from datetime import datetime, timedelta
from django.utils.timezone import make_aware
from django.template.loader import render_to_string
from django.utils.html import strip_tags

# Configuración de la conexión
DATABASE_CONFIG = {
    'username': 'mcxapps',
    'password': 'mcx4ppsd3v',
    'host': 'devdb1.corp.quimmco.com.mx',
    'port': '1531',
    'sid': 'EBSP'
}

# Configuración de logging para ver mensajes en la consola o logs
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


# validar customer number
def validate_customer_number(request):
    # Obtener el parámetro 'order_number' desde el query param
    customer_number = request.GET.get('customer_number')
    if not customer_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro customer_number es obligatorio'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        query = """
                   SELECT COUNT(*) AS cantidad, CUSTOMER_NUMBER, CUSTOMER_NAME
                   FROM APPS.XXGQ_AR_CUSTOMER_SITES_V
                   WHERE CUSTOMER_NUMBER = :customer_number
                   GROUP BY CUSTOMER_NUMBER, CUSTOMER_NAME
               """

        cursor.execute(query, [customer_number])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405})
        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


# Consulta Pedido de Venta
def get_pedido_venta(request):
    # Obtener el parámetro 'order_number' desde el query param
    order_number = request.GET.get('order_number')
    organization_code = request.GET.get('organization_code')

    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro order_number es obligatorio'}, status=400)
    if not organization_code:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro organization_code es obligatorio'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        query = """
                   select * from APPS.XXGQ_INV_EMB_SALES_ORDER where order_number = :order_number AND organization_code = :organization_code
               """

        cursor.execute(query, [order_number, organization_code])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': 'No se encontro el número de pedido de venta.'})
        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


# consulta de disponibilidad de Item
def availability_query(request):
    # Obtener el parámetro 'order_number' desde el query param
    item = request.GET.get('item')
    warehouse = request.GET.get('warehouse')
    quantity = request.GET.get('quantity')
    folio = request.GET.get('folio')
    num = request.GET.get('num')

    if not item:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro item es obligatorio'}, status=400)
    # if not subinventory:
    #     return JsonResponse({'estatus': 'error', 'message': 'El parámetro subinventory es obligatorio'}, status=400)
    if not warehouse:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro warehouse es obligatorio'}, status=400)
    if not quantity:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro quantity es obligatorio'}, status=400)
    if not num:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro num es obligatorio'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        query = """
                    select * from APPS.XXGQ_INV_EMB_AVAILABILITY  WHERE item = :item AND warehouse = :warehouse AND ORDER_NUMBER = :num
                """

        cursor.execute(query, [item, warehouse, num])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        #disponibilidad = data[0].get('AVAILABILITY')

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': f'No se encontro información del item {item}.'})

        if data[0].get('STATUS_FLAG') == 'E':
            return JsonResponse(
                {'data': data, 'status': 405, 'message': f"{data[0].get('STATUS_DESCRIPTION')}"}
            )

        if data[0].get('AVAILABILITY') < int(quantity):
            # cambiar estatus del encabezado a en espera
            try:
                # Cambiar estatus del encabezado a "en espera"
                embarque = EncabezadoEmbarque.objects.get(folio=folio)
                estatus_en_espera = EstatusEmbarques.objects.get(id=6)
                # Asignar la instancia en lugar del ID
                embarque.estatus = estatus_en_espera
                embarque.save()
            except EncabezadoEmbarque.DoesNotExist:
                return JsonResponse({'status': 404, 'message': f'El folio {folio} no existe.'})
            return JsonResponse(
                {'data': data, 'status': 405, 'message': f'No hay disponibilidad del item {item}.'}
            )

        # cambiar estatus
        try:
            # Cambiar estatus del encabezado a En proceso
            embarque = EncabezadoEmbarque.objects.get(folio=folio)
            estatus_en_proceso = EstatusEmbarques.objects.get(id=1)
            # Asignar la instancia en lugar del ID
            embarque.estatus = estatus_en_proceso
            embarque.save()
        except EncabezadoEmbarque.DoesNotExist:
            return JsonResponse({'status': 404, 'message': f'El folio {folio} no existe.'})

        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


# insert layout
def layout_insert_query(embarque):
    dsn = f"{DATABASE_CONFIG['username']}/{DATABASE_CONFIG['password']}@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['sid']}"

    data = []

    try:
        with cx_Oracle.connect(dsn) as connection:
            with connection.cursor() as cursor:
                encabezado_embarque = embarque
                header_id = encabezado_embarque.pedido

                schedule_ship_date = datetime.now()
                request_date = datetime.now()
                # schedule_ship_date = encabezado_embarque.fecha_creacion
                # request_date = encabezado_embarque.fecha_creacion

                shipment_number = encabezado_embarque.folio
                customer_po = encabezado_embarque.ordenC
                num_release = int(encabezado_embarque.num_realese) if encabezado_embarque.num_realese is not None else None

                detalles_encabezado = DetalleEmbarque.objects.filter(folio=encabezado_embarque.folio)

                if not detalles_encabezado:
                    return {"error": False, 'msg': "No hay detalles de embarque para insertar."}

                query = """
                    INSERT INTO XXGQ.XXGQ_AUTO_EMB_PEDIDOS (
                        header_id, ordered_quantity, schedule_ship_date, request_date, item, 
                        shipment_number, subinventario_origen, localizacion_origen, customer_po, num_release
                    ) VALUES (
                        :header_id, :ordered_quantity, :schedule_ship_date, :request_date, :item, 
                        :shipment_number, :subinventario_origen, :localizacion_origen, :customer_po, :num_release
                    )
                """

                # Preparar la lista de datos a insertar
                for detalle in detalles_encabezado:
                    if detalle.bandera != 'C':
                        data.append({
                            "header_id": header_id,
                            "ordered_quantity": detalle.cantidad,
                            "schedule_ship_date": schedule_ship_date,
                            "request_date": request_date,
                            "item": detalle.parte,
                            "shipment_number": shipment_number,
                            "subinventario_origen": detalle.subinventary,
                            "localizacion_origen": detalle.locator,
                            "customer_po": customer_po,
                            "num_release": num_release
                        })

                # Insertar todos los registros de una vez si hay datos
                if data:
                    cursor.executemany(query, data)
                    connection.commit()

                return {"success": True, 'msg': 'Todos los registros insertados correctamente'}
    except cx_Oracle.DatabaseError as e:
        if connection:
            connection.rollback()  # Revertir cambios manualmente (opcional, redundante con 'with')
        error, = e.args
        return {"error": True, "msg": f"Error al insertar: {error.message}"}


# get items empaque
def get_items_empaque(request):
    warehouse = request.GET.get('warehouse')
    order_number = request.GET.get('order_number')

    if not warehouse:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro warehouse es obligatorio.'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None

    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"


        # Agrega condición si llega el parámetro order_number
        if order_number:
            query = """
                        select WAREHOUSE, CATEGORIA, ITEM, ITEM_DESCRIPTION, ON_HAND, AVAILABILITY, LOCATOR, COSTO, PRECIO, LARGO, ANCHO, ALTURA, PESO, UNIDAD_PESO, UNIDAD_DIMENSIONES, STATUS_FLAG, STATUS_DESCRIPTION, ORDER_NUMBER, NAME from APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS where categoria = 'ENVASES Y EMPAQUES' and warehouse = :warehouse and ORDER_NUMBER = :order_number
                    """
            cursor.execute(query, [warehouse, order_number])
        else :
            query = """
                        select distinct item, item_description  from APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS where categoria = 'ENVASES Y EMPAQUES' and warehouse = :warehouse
                    """
            cursor.execute(query, [warehouse])

        #cursor.execute(query, [warehouse,order_number])
        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        #disponibilidad = data[0].get('AVAILABILITY')

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': f'No se encontro información con el No. pedido {order_number}.'})

        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


def get_items_servicio(request):
    warehouse = request.GET.get('warehouse')
    order_number = request.GET.get('order_number')

    if not warehouse:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro warehouse es obligatorio'}, status=400)
    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro order_number es obligatorio.'}, status=400)
    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        query = """
                    select * from APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS where categoria = 'SERVICIOS' and warehouse = :warehouse and ORDER_NUMBER = :order_number
                """

        cursor.execute(query, [warehouse,order_number])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        #disponibilidad = data[0].get('AVAILABILITY')

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': f'No se encontro información con el No. pedido {order_number}.'})

        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


# consulta de disponibilidad item (empaquetado - servicios)
def availability_query_items(request):

    # Obtener el parámetro 'order_number' desde el query param
    item = request.GET.get('item')
    warehouse = request.GET.get('warehouse')
    quantity = request.GET.get('quantity')
    folio = request.GET.get('folio')
    bandera = request.GET.get('bandera')
    customer_number = request.GET.get('customer_number')
    order_number = request.GET.get('order_number')

    if not item:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro item es obligatorio'}, status=400)
    if not warehouse:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro warehouse es obligatorio'}, status=400)
    if not quantity:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro quantity es obligatorio'}, status=400)
    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro order_number es obligatorio.'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        query = """
                    select * from APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS WHERE item = :item AND warehouse = :warehouse AND order_number = :order_number
                """

        cursor.execute(query, [item, warehouse, order_number])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': f'No se encontro información del item {item} con el No. pedido {order_number}.'})

        if data[0].get('STATUS_FLAG') == 'E':
            return JsonResponse(
                {'data': data, 'status': 405, 'message': f"{data[0].get('STATUS_DESCRIPTION')}"}
            )

        if data[0].get('AVAILABILITY') < int(quantity):

            if warehouse != 'I22' or  bandera != 'C':
                # cambiar estatus del encabezado a en espera
                try:
                    # Cambiar estatus del encabezado a "en espera"
                    embarque = EncabezadoEmbarque.objects.get(folio=folio)
                    estatus_en_espera = EstatusEmbarques.objects.get(id=6)
                    # Asignar la instancia en lugar del ID
                    embarque.estatus = estatus_en_espera
                    embarque.save()
                except EncabezadoEmbarque.DoesNotExist:
                    return JsonResponse({'status': 404, 'message': f'El folio {folio} no existe.'})
                return JsonResponse(
                    {'data': data, 'status': 405, 'message': f'No hay disponibilidad del item {item}.'}
                )
            elif bandera == 'C' and FacturacionEmpaque.objects.filter(Customer_Number=customer_number, Operating_Unit=warehouse, Facturation=True).exists():
                return JsonResponse({'estado': 2, 'status': 200,'data': data,  'facturacion': True, 'message': f'No hay disponibilidad del item {item}.'},
                                    safe=False) # 2

        # Retornar los datos en formato JSON
        return JsonResponse({'estado': 1, 'data': data,'status': 200, 'disponibilidad': True }, safe=False) #1
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


# catalogos

class EmbarqueListView(APIView):

    def get(self, request):
        embarques = Embarques.objects.all()
        serializer = EmbarqueSerializer(embarques, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        folio = request.data.get('folio')
        placas = request.data.get('placas')
        sello = request.data.get('sello')  # Solo el ID del sello
        caja = request.data.get('caja')
        linea_transportista_id = request.data.get('linea_transportista')  # Solo el ID de la línea de transportista
        nombre_operador = request.data.get('nombre_operador')
        peso = request.data.get('peso')
        autorizacion_semarnat = request.data.get('autorizacion_semarnat')
        comunicaciones = request.data.get('comunicaciones')
        NoNomina = request.data.get('NoNomina')

        # Verificar si ya existe un registro con el folio dado
        try:
            embarque = Embarques.objects.get(folio=folio)
            if not peso:
                # Si existe, actualizar el registro existente
                embarque.placas = placas
                embarque.sello = sello
                embarque.caja = caja
                embarque.linea_transportista = linea_transportista_id
                embarque.nombre_operador = nombre_operador
                embarque.autorizacion_semarnat = autorizacion_semarnat
                embarque.permiso_comunicaciones = comunicaciones
                embarque.save()
            else:
                embarque.peso = peso
                embarque.save()


                message = 'Embarque actualizado exitosamente'
        except Embarques.DoesNotExist:
            # Si no existe, crear un nuevo registro
            embarque = Embarques.objects.create(
                folio=folio,
                placas=placas,
                sello=sello,
                caja=caja,
                linea_transportista=linea_transportista_id,
                nombre_operador=nombre_operador,
                peso=peso,
                autorizacion_semarnat=autorizacion_semarnat,
                permiso_comunicaciones=comunicaciones
            )
            message = 'Embarque creado exitosamente'

        if folio:
            try:
                if not peso:
                    encabezado = EncabezadoOrdenSalida.objects.get(folio=folio)
                    estatus_3 = EstatusOrdenSalida.objects.get(id=3)
                    encabezado.estatus = estatus_3
                    encabezado.save()
                    embarque.save()
                    log = Log_Orden.objects.create(
                        folio=folio,
                        estatus=3,
                        usuario=NoNomina
                    )
            except EncabezadoOrdenSalida.DoesNotExist:
                return Responses.error(data={'error': 'El EncabezadoOrdenSalida no existe'},
                                       status=status.HTTP_400_BAD_REQUEST)
            except EstatusOrdenSalida.DoesNotExist:
                return Responses.error(data={'error': 'El EstatusOrdenSalida con valor 3 no existe'},
                                       status=status.HTTP_400_BAD_REQUEST)

        return Responses.success(data={'message': message + ' y EncabezadoOrdenSalida actualizado'},
                                 status=status.HTTP_201_CREATED)


class EmbarqueDetailView(APIView):

    def get_object(self, folio):
        # Cambia el nombre del parámetro pk a folio
        try:
            # Buscar el registro de embarque por su folio en lugar de la pk
            return Embarques.objects.get(folio=folio)
        except Embarques.DoesNotExist:
            raise Http404

    def get(self, request, folio):
        try:
            # Usa el método get_object para obtener el registro de embarque por su folio
            embarque = self.get_object(folio)
            serializer = EmbarqueSerializer(embarque)
            return Responses.success(data=serializer.data)
        except ObjectDoesNotExist:
            # Maneja la excepción si el objeto no existe
            return Responses.error(message='El registro de embarque no existe', status=404)
        except Exception as e:
            # Maneja otras excepciones no especificadas
            return Responses.error(message=str(e), status=500)

        # Si no se ha devuelto ninguna respuesta antes de llegar aquí,
        # significa que no se encontró el registro
        return Responses.error(message='No se encontró ningún registro con el folio proporcionado', status=404)

    def put(self, request, folio):
        # Usa el método get_object para obtener el registro de embarque por su folio
        embarque = self.get_object(folio)
        serializer = EmbarqueSerializer(embarque, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, folio):
        # Usa el método get_object para obtener el registro de embarque por su folio
        embarque = self.get_object(folio)
        embarque.delete()
        return Responses.success(status=status.HTTP_204_NO_CONTENT)


class TransportistaList(APIView):


    # Obtener lista de productos de materia prima
    def get(self, request):
        try:
            operating = request.query_params.get('Operating_Unit')
            nomina = request.query_params.get('nomina')

            if not CustomUser1.objects.filter(NoNomina=nomina, is_active=True).exists():
                return Responses.error(data={'msg': 'La nomina ingresada no existe'}, status=405)

            # usuario = CustomUser1.objects.get(NoNomina=nomina, is_active=True)
            plantas_usuario_id = list(PlantasUsuario.objects.filter(NoNomina=nomina, is_active=True).values_list('ClavePlanta_id', flat=True))

            plantas_clave = list(Planta.objects.filter(id__in=plantas_usuario_id).values_list('ClavePlanta', flat=True))

            transportista = TransportistaEmbarques.objects.filter(is_active=True).order_by('id')

            if operating:
                transportista = transportista.filter(Operating_Unit=operating)

            serializer = TransportistaSerializer(transportista, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )

    # Crear o actualizar un producto de materia prima
    def post(self, request):
        try:
            # Validar campos requeridos
            if 'planta_nombre' not in request.data:
                return Responses.error(data={'status': 'error', 'message': 'El campo ´planta es requerido.'}, status=400)

            # Obtener datos
            Operating_Unit = request.data.get('Operating_Unit')
            planta = request.data.get('planta_nombre')
            Transportista = request.data.get('Transportista')
            Nombre_corto = request.data.get('Nombre_corto')

            if not Planta.objects.filter(Planta=planta).exists():
                return Responses.error(data={'message': 'La planta ingresada no existe'}, status=400)

            # Crear nuevo producto
            transportista = TransportistaEmbarques.objects.create(
                Operating_Unit=Operating_Unit,
                planta_nombre=planta,
                Transportista=Transportista,
                Nombre_corto=Nombre_corto
            )
            serializer = TransportistaSerializer(transportista)
            return Responses.success(data=serializer.data, status=201)

        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )


class TransportistaDetail(APIView):

    def get_object(self, pk):
        try:
            return TransportistaEmbarques.objects.get(pk=pk)
        except TransportistaEmbarques.DoesNotExist:
            raise NotFound({'status': 404, 'message': 'Error', 'data': {'message': 'El transportista proporcionado no existe.'}})

    def get(self, request, pk):
        transporte = self.get_object(pk)
        serializer = TransportistaSerializer(transporte)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            # Obtener cliente por ID
            transporte = TransportistaEmbarques.objects.get(pk=pk)

            # Obtener datos del request con valores por defecto
            transporte.Operating_Unit = request.data.get('Operating_Unit', transporte.Operating_Unit)
            transporte.planta_nombre = request.data.get('planta_nombre')
            transporte.Transportista = request.data.get('Transportista', transporte.Transportista)
            transporte.Nombre_corto = request.data.get('Nombre_corto', transporte.Nombre_corto)


            # Guardar cambios
            transporte.save()

            # Serializar cliente actualizado
            serializer = TransportistaSerializer(transporte)
            return Responses.success(data=serializer.data)
        except TransportistaEmbarques.DoesNotExist:
            return Responses.error(data={'message': 'Transportista no encontrado.'}, status=404)
        except Exception as e:
            return Responses.error(data={'message': 'Error en el servicio', 'error': str(e)}, status=500)

    def delete(self, request, pk):
        transporte = self.get_object(pk)
        transporte.is_active = False
        transporte.save()
        return Responses.deleted(status=204)


# catalogo tamaño de unidades
class TamanoUnidadesList(APIView):


    # Obtener lista de productos de materia prima
    def get(self, request):
        try:
            transportista = TamanoUnidades.objects.filter(is_active=True).order_by('id')
            serializer = TamanoUnidadSerializer(transportista, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )

    # Crear o actualizar un producto de materia prima
    def post(self, request):
        try:
            # Validar campos requeridos
            if 'Unit' not in request.data:
                return Responses.error(data={'status': 'error', 'message': 'El campo Unit es requerido.'}, status=400)

            # Obtener datos
            unidad = request.data.get('Unit')

            # Crear
            tamano_unidad = TamanoUnidades.objects.create(
                Unit=unidad
            )
            serializer = TamanoUnidadSerializer(tamano_unidad)
            return Responses.success(data=serializer.data, status=201)

        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )


class TamanoUnidadesDetail(APIView):

    def get_object(self, pk):
        try:
            return TamanoUnidades.objects.get(pk=pk)
        except TamanoUnidades.DoesNotExist:
            raise NotFound({'status': 404, 'message': 'Error', 'data': {'message': 'El tamaño de unidad proporcionado no existe.'}})

    def get(self, request, pk):
        tamano_unidad = self.get_object(pk)
        serializer = TamanoUnidadSerializer(tamano_unidad)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            # Obtener cliente por ID
            tamano_unidad = TamanoUnidades.objects.get(pk=pk)

            # Obtener datos del request con valores por defecto
            tamano_unidad.Unit = request.data.get('Unit', tamano_unidad.Unit)

            # Guardar cambios
            tamano_unidad.save()

            # Serializar cliente actualizado
            serializer = TamanoUnidadSerializer(tamano_unidad)
            return Responses.success(data=serializer.data)
        except TamanoUnidades.DoesNotExist:
            return Responses.error(data={'message': 'Tamaño de unidad no encontrado.'}, status=404)
        except Exception as e:
            return Responses.error(data={'message': 'Error en el servicio', 'error': str(e)}, status=500)

    def delete(self, request, pk):
        tamano_unidad = self.get_object(pk)
        tamano_unidad.is_active = False
        tamano_unidad.save()
        return Responses.deleted(status=204)


class EmpaqueList(APIView):

    # Obtener lista de productos de materia prima
    def get(self, request):
        try:
            empaque = Empaque.objects.filter(is_active=True).order_by('id')
            serializer = EmpaqueSerializer(empaque, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )

    # Crear o actualizar un producto de materia prima
    def post(self, request):
        try:
            # Validar campos requeridos
            if 'Descripcion' not in request.data:
                return Responses.error(data={'status': 'error', 'message': 'El campo Descripcion es requerido.'}, status=400)

            # Obtener datos
            descripcion = request.data.get('Descripcion')
            medida = request.data.get('Medida')
            peso = request.data.get('Peso')
            unidad = request.data.get('Unidad')

            # Crear
            empaque = Empaque.objects.create(
                Descripcion=descripcion,
                Medida=medida,
                Peso=peso,
                Unidad=unidad
            )
            serializer = EmpaqueSerializer(empaque)
            return Responses.success(data=serializer.data, status=201)

        except Exception as e:
            print(e)
            return Responses.error(
                data={'status': 'error', 'message': 'Error en el servicio', 'error': str(e)},
                status=500
            )


class EmpaqueDetail(APIView):

    def get_object(self, pk):
        try:
            return Empaque.objects.get(pk=pk)
        except Empaque.DoesNotExist:
            raise NotFound({'status': 404, 'message': 'Error', 'data': {'message': 'El empaque proporcionado no existe.'}})

    def get(self, request, pk):
        empaque = self.get_object(pk)
        serializer = EmpaqueSerializer(empaque)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            # Obtener cliente por ID
            empaque = Empaque.objects.get(pk=pk)

            # Obtener datos del request con valores por defecto
            empaque.Descripcion = request.data.get('Descripcion', empaque.Descripcion)
            empaque.Medida = request.data.get('Medida', empaque.Medida)
            empaque.Peso = request.data.get('Unit', empaque.Peso)
            empaque.Unidad = request.data.get('Unit', empaque.Unidad)

            # Guardar cambios
            empaque.save()

            # Serializar cliente actualizado
            serializer = EmpaqueSerializer(empaque)
            return Responses.success(data=serializer.data)
        except Empaque.DoesNotExist:
            return Responses.error(data={'message': 'Empaque no encontrado.'}, status=404)
        except Exception as e:
            return Responses.error(data={'message': 'Error en el servicio', 'error': str(e)}, status=500)

    def delete(self, request, pk):
        empaque = self.get_object(pk)
        empaque.is_active = False
        empaque.save()
        return Responses.deleted(status=204)


class IncotermListCreateAPIView(APIView):

    def get(self, request):
        org_code = request.query_params.get('wh') # warehouse
        customer_number = request.query_params.get('customer_number')
        incoterms = Incoterm.objects.filter(is_active=True).order_by('id')

        if org_code:
            incoterms = incoterms.filter(Operating_Unit=org_code)
        if customer_number:
            incoterms = incoterms.filter(Customer_number=customer_number)

        serializer = IncotermSerializer(incoterms, many=True)

        return Responses.success(data=serializer.data)

    def post(self, request):
        serializer = IncotermSerializer(data=request.data)
        if serializer.is_valid():
            # Validar si ya existe un registro con el mismo Customer_number y Planta
            customer_number = serializer.validated_data.get('Customer_number')
            planta = serializer.validated_data.get('Planta')

            if Incoterm.objects.filter(Q(Customer_number=customer_number) & Q(Planta=planta), is_active=True).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta}."},
                    status=405
                )

            serializer.save()
            return Responses.success(data=serializer.data, status=201)
        return Responses.error(data=serializer.errors, status=400)


class IncotermDetailAPIView(APIView):

    def get_object(self, pk):
        try:
            return Incoterm.objects.get(pk=pk, is_active=True)
        except Incoterm.DoesNotExist:
            return None

    def get(self, request, pk):
        incoterm = self.get_object(pk)
        if incoterm is None:
            return Responses.error(data={'error': 'Incoterm not found'}, status=404)
        serializer = IncotermSerializer(incoterm)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        incoterm = self.get_object(pk)
        if incoterm is None:
            return Responses.error(data={'error': 'Incoterm not found'}, status=404)
        serializer = IncotermSerializer(incoterm, data=request.data)

        if serializer.is_valid():
            # Validar si ya existe un registro con el mismo Customer_number y Planta, excluyendo el actual
            customer_number = serializer.validated_data.get('Customer_number')
            planta = serializer.validated_data.get('Planta')

            if Incoterm.objects.filter(
                    Q(Customer_number=customer_number) & Q(Planta=planta) & ~Q(id=incoterm.id), is_active=True
            ).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta}."},
                    status=405
                )

            serializer.save()
            return Responses.updated(data=serializer.data)
        return Responses.error(data=serializer.errors, status=400)

    def delete(self, request, pk):
        incoterm = self.get_object(pk)
        if incoterm is None:
            return Responses.error(data={'error': 'Incoterm not found'}, status=404)

        incoterm.is_active = False
        incoterm.save()
        return Responses.deleted(data={'message': 'Incoterm deleted'}, status=204)


class DocumentosClientesAPIView(APIView):

    def get(self, request):
        documentos = DocumentosClientes.objects.filter(is_active=True).order_by('id')
        serializer = DocumentosClientesSerializer(documentos, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):

        serializer = DocumentosClientesSerializer(data=request.data)
        if serializer.is_valid():
            # Validar si ya existe un registro con el mismo Customer_number y Planta
            customer_number = serializer.validated_data.get('Customer_number')
            planta = serializer.validated_data.get('Planta')

            if DocumentosClientes.objects.filter(Q(Customer_number=customer_number) & Q(Planta=planta), is_active=True).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta}."},
                    status=405
                )

            serializer.save()
            return Responses.success(data=serializer.data, status=201)
        return Responses.error(data=serializer.errors, status=400)


class DocumentosClientesDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return DocumentosClientes.objects.get(pk=pk)
        except DocumentosClientes.DoesNotExist:
            return None

    def get(self, request, pk):
        documento = self.get_object(pk)
        if documento is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = DocumentosClientesSerializer(documento)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        documento = self.get_object(pk)
        if documento is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = DocumentosClientesSerializer(documento, data=request.data)
        if serializer.is_valid():
            # Validar si ya existe un registro con el mismo Customer_number y Planta
            customer_number = serializer.validated_data.get('Customer_number')
            planta = serializer.validated_data.get('Planta')

            if DocumentosClientes.objects.filter(
                    Q(Customer_number=customer_number) & Q(Planta=planta) & ~Q(id=documento.id), is_active=True
            ).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta}."},
                    status=405
                )

            serializer.save()
            return Responses.success(serializer.data, status=200)
        return Responses.updated(data=serializer.errors, status=400)

    def delete(self, request, pk):
        documento = self.get_object(pk)
        if documento is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        documento.is_active = False
        documento.save()
        return Response({"message": "Registro eliminado"}, status=204)


class ClienteContenedoresAPIView(APIView):

    def get(self, request):
        cliente = ClienteContenedores.objects.filter(is_active=True).order_by('id')
        Customer_Number = request.query_params.get('customer_number')
        Operating_Unit = request.query_params.get('org')

        if Customer_Number is not None:
            cliente = cliente.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit)
            if len(cliente) == 0:
                return Responses.error(data={'msg': 'No se encontró el cliente.'}, status=405)

            if not cliente.get().Container:
                #serializer = ClientesContenedoresSerializer(cliente, many=True)
                return Responses.error(data={'msg': 'No necesita contenedor retornable.'}, status=405)

        serializer = ClientesContenedoresSerializer(cliente, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            if 'planta_nombre' not in request.data:
                return Responses.error(data={'message': 'El campo planta_nombre es requerido.'})
            if 'Clientes' not in request.data:
                return Responses.error(data={'message': 'El campo Clientes es requerido.'})

            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            Customer_Number = request.data.get('Customer_Number')
            Clientes = request.data.get('Clientes')
            Container = request.data.get('Container')

            # Validar si ya existe un registro con el mismo Customer_number y Planta

            if ClienteContenedores.objects.filter(Q(Customer_Number=Customer_Number) & Q(planta_nombre=planta_nombre), is_active=True).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en la planta {planta_nombre}."},
                    status=405
                )

            if Container and  FacturacionEmpaque.objects.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit, is_active=True, Facturation=True).exclude(
                    Operating_Unit='I22').exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en el Catalogo de Facturación Empaque en la planta {planta_nombre}."},
                    status=405
                )


            contenedor = ClienteContenedores.objects.create(
                Operating_Unit=Operating_Unit,
                planta_nombre=planta_nombre,
                Customer_Number=Customer_Number,
                Clientes=Clientes,
                Container=Container
            )

            serializer = ClientesContenedoresSerializer(contenedor)
            return Responses.success(data=serializer.data, status=201)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class ClienteContenedoresDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return ClienteContenedores.objects.get(pk=pk, is_active=True)
        except ClienteContenedores.DoesNotExist:
            return None

    def get(self, request, pk):
        contenedor = self.get_object(pk)
        if contenedor is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = ClientesContenedoresSerializer(contenedor)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        try:
            contenedor = self.get_object(pk)
            if contenedor is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            Customer_Number = request.data.get('Customer_Number')
            Clientes = request.data.get('Clientes')
            Container = request.data.get('Container')

            if ClienteContenedores.objects.filter(
                    Q(Customer_Number=Customer_Number) & Q(planta_nombre=planta_nombre) & ~Q(id=contenedor.id), is_active=True
            ).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en la planta {planta_nombre}."},
                    status=405
                )

            if Container and  FacturacionEmpaque.objects.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit, is_active=True, Facturation=True).exclude(
                    Operating_Unit='I22').exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en el Catalogo de Facturación Empaque en la planta {planta_nombre}."},
                    status=405
                )

            contenedor.Operating_Unit = Operating_Unit
            contenedor.planta_nombre = planta_nombre
            contenedor.Customer_Number = Customer_Number
            contenedor.Clientes = Clientes
            contenedor.Container = Container
            contenedor.save()

            serializer = ClientesContenedoresSerializer(contenedor)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        documento = self.get_object(pk)
        if documento is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        documento.is_active = False
        documento.save()
        return Response({"message": "Registro eliminado"}, status=204)


class FacturacionEmpaqueAPIView(APIView):

    def get(self, request):
        cliente = FacturacionEmpaque.objects.filter(is_active=True).order_by('id')

        Customer_Number = request.query_params.get('customer_number')
        Operating_Unit = request.query_params.get('org')

        if Customer_Number is not None:
            cliente = cliente.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit)
            if len(cliente) == 0:
                return Responses.error(data={'msg': 'No se encontró el cliente.'}, status=405)

            if not cliente.get().Facturation:
                # serializer = ClientesContenedoresSerializer(cliente, many=True)
                return Responses.error(data={'msg': 'No necesita facturación de empaque.'}, status=405)

        serializer = FacturacionEmpaqueSerializer(cliente, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            if 'planta_nombre' not in request.data:
                return Responses.error(data={'message': 'El campo planta_nombre es requerido.'})
            if 'Clientes' not in request.data:
                return Responses.error(data={'message': 'El campo Clientes es requerido.'})

            Operating_Unit = request.data.get('Operating_Unit')
            Planta = request.data.get('planta_nombre')
            Customer_number = request.data.get('Customer_Number')
            Cliente = request.data.get('Clientes')
            Facturation = request.data.get('Facturation')

            if FacturacionEmpaque.objects.filter(
                    Q(Customer_Number=Customer_number) & Q(planta_nombre=Planta), is_active=True).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_number} ya existe en la planta {Planta}."},
                    status=405
                )

            if Facturation and  ClienteContenedores.objects.filter(Customer_Number=Customer_number, Operating_Unit=Operating_Unit, is_active=True,  Container=True).exclude(
                    Operating_Unit='I22').exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_number} ya existe en el Catalogo de Cliente Contenedor en la planta {Planta}."},
                    status=405
                )

            contenedor = FacturacionEmpaque.objects.create(
                Operating_Unit=Operating_Unit,
                planta_nombre=Planta,
                Customer_Number=Customer_number,
                Clientes=Cliente,
                Facturation=Facturation
            )

            serializer = FacturacionEmpaqueSerializer(contenedor)
            return Responses.success(data=serializer.data, status=201)
        except Exception as e:
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class FacturacionEmpaqueDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return FacturacionEmpaque.objects.get(pk=pk, is_active=True)
        except FacturacionEmpaque.DoesNotExist:
            return None

    def get(self, request, pk):
        contenedor = self.get_object(pk)
        if contenedor is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = FacturacionEmpaqueSerializer(contenedor)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        try:
            contenedor = self.get_object(pk)
            if contenedor is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            Operating_Unit = request.data.get('Operating_Unit')
            Planta = request.data.get('planta_nombre')
            Customer_Number = request.data.get('Customer_Number')
            Cliente = request.data.get('Clientes')
            Facturation = request.data.get('Facturation')

            if FacturacionEmpaque.objects.filter(
                    Q(Customer_Number=Customer_Number) & Q(planta_nombre=Planta) & ~Q(id=contenedor.id), is_active=True
            ).exclude(id=contenedor.id).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en la planta {Planta}."},
                    status=405
                )

            if Facturation and  ClienteContenedores.objects.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit, is_active=True, Container=True).exclude(
                    Operating_Unit='I22').exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {Customer_Number} ya existe en el Catalogo de Cliente Contenedor en la planta {Planta}."},
                    status=405
                )

            contenedor.Operating_Unit = Operating_Unit
            contenedor.planta_nombre = Planta
            contenedor.Customer_Number = Customer_Number
            contenedor.Clientes = Cliente
            contenedor.Facturation = Facturation
            contenedor.save()

            serializer = FacturacionEmpaqueSerializer(contenedor)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        documento = self.get_object(pk)
        if documento is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        documento.is_active = False
        documento.save()
        return Response({"message": "Registro eliminado"}, status=204)


class EstandarPackAPIView(APIView):

    def get(self, request):

        pack = EstandarPack.objects.filter(is_active=True).order_by('id')

        customer_number = request.query_params.get('customer_number', None)
        item_m1 = request.query_params.get('item_m1', None)
        if customer_number:
            pack = pack.filter(Customer_Number=customer_number)
            if len(pack) == 0:
                return Responses.error(data={'msg': f'No se encontró el cliente {customer_number} en Estandar Pack.'}, status=405)

            if item_m1:
                pack = pack.filter(ItemM1=item_m1)
                if len(pack) == 0:
                    return Responses.error(data={'msg': f'No se encontró el ítem {item_m1} en Estandar Pack.'}, status=405)


        serializer = EstandarPackSerializer(pack, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            if 'Customer_Number' not in request.data:
                return Responses.error(data={'message': 'El campo Customer_Number es requerido.'})
            if 'Cliente' not in request.data:
                return Responses.error(data={'message': 'El campo Clientes es requerido.'})

            Customer_Number = request.data.get('Customer_Number')
            Cliente = request.data.get('Cliente')
            ItemM1 = request.data.get('ItemM1')
            Peso = request.data.get('Peso')
            Linea = request.data.get('Linea')
            Parte = request.data.get('Parte')
            ItemM2 = request.data.get('ItemM2')
            Pz = request.data.get('Pz')
            Item_Description = request.data.get('Item_Description')
            Cantidad = request.data.get('Cantidad')
            itemEmp = request.data.get('itemEmp')
            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')

            # item y customer campos unicos
            # Validar si ya existe un registro con el mismo Customer_Number e ItemM1
            if EstandarPack.objects.filter(
                    Customer_Number=Customer_Number,
                    ItemM1=ItemM1,
                    itemEmp=itemEmp,
                    Operating_Unit=Operating_Unit
            ).exists():
                return Responses.error(
                    data={
                        'msg': f'No es posible registrar el empaque {itemEmp} porque ya existe para el ítem {ItemM1} y '
                               f'cliente {Customer_Number} en la planta {planta_nombre}.'
                    },
                    status=405
                )

            # if not Empaque.objects.filter(id=TipoEmp).exists():
            #     return Responses.error(data={'msg': 'El Tipo de Empaque proporcionado no existe.'})

            # get_empaque = Empaque.objects.get(id=TipoEmp)

            contenedor = EstandarPack.objects.create(
                Customer_Number=Customer_Number,
                Cliente=Cliente,
                ItemM1=ItemM1,
                Peso=Peso,
                Linea=Linea,
                Parte=Parte,
                ItemM2=ItemM2,
                Pz=Pz,
                Cantidad=Cantidad,
                itemEmp=itemEmp,
                Item_Description=Item_Description,
                Operating_Unit=Operating_Unit,
                planta_nombre=planta_nombre
            )

            serializer = EstandarPackSerializer(contenedor)
            return Responses.success(data=serializer.data, status=201)
        except Exception as e:
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class EstandarPackDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return EstandarPack.objects.get(pk=pk, is_active=True)
        except EstandarPack.DoesNotExist:
            return None

    def get(self, request, pk):
        estandar = self.get_object(pk)
        if estandar is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = EstandarPackSerializer(estandar)
        return Responses.success(data=serializer.data, status=200)


    def put(self, request, pk):
        try:
            estandar = self.get_object(pk)
            if estandar is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            Customer_Number = request.data.get('Customer_Number')
            Cliente = request.data.get('Cliente')
            ItemM1 = request.data.get('ItemM1')
            Peso = request.data.get('Peso')
            Linea = request.data.get('Linea')
            Parte = request.data.get('Parte')
            ItemM2 = request.data.get('ItemM2')
            Pz = request.data.get('Pz')
            TipoEmp = request.data.get('TipoEmp')
            Cantidad = request.data.get('Cantidad')
            itemEmp = request.data.get('itemEmp')
            Item_Description = request.data.get('Item_Description')
            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')

            # if not Empaque.objects.filter(id=TipoEmp).exists():
            #     return Responses.error(data={'message': 'El Tipo de Empaque proporcionado no existe.'})

            if EstandarPack.objects.filter(
                    Customer_Number=Customer_Number,
                    ItemM1=ItemM1,
                    itemEmp=itemEmp,
                    Operating_Unit=Operating_Unit
            ).exists():
                return Responses.error(
                    data={
                        'msg': f'No es posible registrar el empaque {itemEmp} porque ya existe para el Ítem {ItemM1} y '
                               f'No. cliente {Customer_Number} en la Planta {planta_nombre}.'
                    },
                    status=405
                )

            estandar.Customer_Number = Customer_Number
            estandar.Cliente = Cliente
            estandar.ItemM1 = ItemM1
            estandar.Peso = Peso
            estandar.Linea = Linea
            estandar.Parte = Parte
            estandar.ItemM2 = ItemM2
            estandar.Pz = Pz
            estandar.TipoEmp_id = TipoEmp
            estandar.Cantidad = Cantidad
            estandar.itemEmp = itemEmp
            estandar.Operating_Unit = Operating_Unit
            estandar.planta_nombre = planta_nombre
            estandar.Item_Description = Item_Description

            estandar.save()

            serializer = EstandarPackSerializer(estandar)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


    def delete(self, request, pk):
        estandar = self.get_object(pk)
        if estandar is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        estandar.is_active = False
        estandar.save()
        return Response({"message": "Registro eliminado"}, status=204)


class ProveedorAPIView(APIView):

    def get(self, request, pk=None):

        # Obtener un proveedor específico o todos los proveedores
        if pk:
            try:
                proveedor = Proveedor.objects.get(pk=pk, is_active=True)
            except Proveedor.DoesNotExist:
                return Responses.error(
                    data={"detail": "Proveedor no encontrado."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            serializer = ProveedorSerializer(proveedor)
            return Responses.success(data=serializer.data)
        else:
            customer_number = request.query_params.get('customer_number')
            org_code = request.query_params.get('wh') # whare house
            proceso = request.query_params.get('proceso')

            proveedores = Proveedor.objects.filter(is_active=True).order_by('id')

            if org_code and customer_number and proceso:

                proveedores = proveedores.filter(
                clientes__Operating_Unit=org_code,
                clientes__Customer_number=customer_number,
                clientes__procesos__Items__icontains=proceso,
                clientes__is_active=True,
                clientes__procesos__is_active=True
                ).first()
                #item = proveedores.filter(clientes__procesos__Items__icontains=proceso,)

                serializer = ProveedorSerializer(proveedores)
                return Responses.success(data=serializer.data)

            serializer = ProveedorSerializer(proveedores, many=True)
            return Responses.success(data=serializer.data)

    def post(self, request):
        # Crear un nuevo proveedor
        serializer = ProveedorSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        # Actualizar un proveedor existente
        try:
            proveedor = Proveedor.objects.get(pk=pk, is_active=True)
        except Proveedor.DoesNotExist:
            return Response(
                {"detail": "Proveedor no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ProveedorSerializer(proveedor, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.updated(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        # Eliminar un proveedor
        try:
            proveedor = Proveedor.objects.get(pk=pk)
        except Proveedor.DoesNotExist:
            return Responses.error(
                data={"detail": "Proveedor no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        proveedor.is_active = False
        proveedor.save()
        return Responses.deleted(
            data={"detail": "Proveedor eliminado correctamente."},
            status=status.HTTP_204_NO_CONTENT,
        )


class ClientesAPIView(APIView):

    def get(self, request, pk=None):
        # Obtener un cliente específico o todos los clientes
        if pk:
            try:
                cliente = Clientes.objects.get(pk=pk)
            except Clientes.DoesNotExist:
                return Responses.error(
                    data={"detail": "Cliente no encontrado."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            serializer = ClientesSerializer(cliente)
            return Responses.success(data=serializer.data)
        else:
            idProv = request.query_params.get('idProv')
            org_code = request.query_params.get('org_code')
            customer_number = request.query_params.get('customer_number')

            clientes = Clientes.objects.filter(is_active=True).order_by('id')

            if idProv is not None:
                clientes = clientes.filter(idProv=idProv)
            if org_code is not None:
                clientes = clientes.filter(Operating_Unit=org_code)
            if customer_number is not None:
                clientes = clientes.filter(Customer_number=customer_number)


            serializer = ClientesSerializer(clientes, many=True)
            return Responses.success(data=serializer.data)

    def post(self, request):
        # Crear un nuevo cliente
        serializer = ClientesSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.success(data=serializer.data, status=status.HTTP_201_CREATED)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        # Actualizar un cliente existente
        try:
            cliente = Clientes.objects.get(pk=pk, is_active=True)
        except Clientes.DoesNotExist:
            return Response(
                {"detail": "Cliente no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClientesSerializer(cliente, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Responses.updated(data=serializer.data)
        return Responses.error(data=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        # Eliminar un cliente
        try:
            cliente = Clientes.objects.get(pk=pk)
        except Clientes.DoesNotExist:
            return Response(
                {"detail": "Cliente no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        cliente.is_active = False
        cliente.save()
        return Response(
            {"detail": "Cliente eliminado correctamente."},
            status=status.HTTP_204_NO_CONTENT,
        )


class ProcesosAPIView(APIView):

    def get(self, request):
        procesos = Procesos.objects.filter(is_active=True).order_by('id')
        idCliente = request.query_params.get('idCliente')
        item = request.query_params.get('item')

        if idCliente is not None:
            procesos = procesos.filter(idCliente=idCliente)
        if item is not None:
            procesos = procesos.filter(Items__icontains=item)

        serializer = ProcesosSerializer(procesos, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            if 'Proceso' not in request.data:
                return Responses.error(data={'message': 'El campo Proceso es requerido.'})
            if 'Items' not in request.data:
                return Responses.error(data={'message': 'El campo Items es requerido.'})

            idCliente = request.data.get('idCliente')
            Proceso = request.data.get('Proceso')
            Items = request.data.get('Items')

            if not Clientes.objects.filter(id=idCliente).exists():
                return Responses.error(data={'message': 'El Cliente proporcionado no existe.'})

            contenedor = Procesos.objects.create(
                idCliente_id=idCliente,
                Proceso=Proceso,
                Items=Items,
            )

            serializer = ProcesosSerializer(contenedor)
            return Responses.success(data=serializer.data, status=201)
        except Exception as e:
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class ProcesosDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return Procesos.objects.get(pk=pk, is_active=True)
        except Procesos.DoesNotExist:
            return None

    def get(self, request, pk):
        procesos = self.get_object(pk)
        if procesos is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = ProcesosSerializer(procesos)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        try:
            procesos = self.get_object(pk)
            if procesos is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            idCliente = request.data.get('idCliente')
            Proceso = request.data.get('Proceso')
            Items = request.data.get('Items')

            if not Clientes.objects.filter(id=idCliente).exists():
                return Responses.error(data={'message': 'El Cliente proporcionado no existe.'})

            procesos.idCliente_id = idCliente
            procesos.Proceso = Proceso
            procesos.Items = Items

            procesos.save()

            serializer = ProcesosSerializer(procesos)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        estandar = self.get_object(pk)
        if estandar is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        estandar.is_active = False
        estandar.save()
        return Response({"message": "Registro eliminado"}, status=204)

#@method_decorator(csrf_exempt, name='dispatch')
class CertificadoOrigenAPIView(APIView):

    def get(self, request):
        Customer_Number = request.query_params.get('customer_number')
        Operating_Unit = request.query_params.get('org')

        certificado = CertificadoOrigen.objects.filter(is_active=True).order_by('id')

        if Customer_Number is not None and Operating_Unit is not None:
            certificado = certificado.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit)

        serializer = CertificadoOrigenSerializer(certificado, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            # Extraer campos principales del request
            operating_unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            customer_number = request.data.get('Customer_Number')
            fecha_vencimiento = request.data.get('Fecha_Vencimiento')
            fecha_creacion = request.data.get('Fecha_Creacion')
            cliente = request.data.get('Clientes')
            documentos2 = request.FILES.getlist('Documentos')


            # Validar campos requeridos
            if not all([operating_unit, planta_nombre, customer_number, fecha_vencimiento]):
                return Responses.error(data={'message': 'Todos los campos principales son requeridos.'},
                                status=status.HTTP_400_BAD_REQUEST)

            if CertificadoOrigen.objects.filter(
                    Q(Customer_Number=customer_number) & Q(planta_nombre=planta_nombre), is_active=True).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta_nombre}."},
                    status=405
                )

            # Crear el certificado de origen
            certificado = CertificadoOrigen.objects.create(
                Operating_Unit=operating_unit,
                planta_nombre=planta_nombre,
                Customer_Number=customer_number,
                Fecha_Vencimiento=fecha_vencimiento,
                Fecha_Creacion=fecha_creacion,
                Clientes=cliente
            )

            # Asociar documentos al certificado
            documentos_creados = []
            for archivo in documentos2:
                doc = Documento.objects.create(
                    certificado=certificado,
                    documento=archivo,
                )
                documentos_creados.append(doc)

            # Serializar y devolver la respuesta
            certificado_serializer = CertificadoOrigenSerializer(certificado)
            documentos_serializer = DocumentoSerializer(documentos_creados, many=True)
            return Responses.success(data={
                'certificado': certificado_serializer.data,
                'documentos': documentos_serializer.data,
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({'message': f'Error interno del servidor: {str(e)}'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CertificadoOrigenDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return CertificadoOrigen.objects.get(pk=pk, is_active=True)
        except CertificadoOrigen.DoesNotExist:
            return None

    def get(self, request, pk):
        certificado = self.get_object(pk)
        if certificado is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = CertificadoOrigenSerializer(certificado)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        try:
            certificado = self.get_object(pk)
            if certificado is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            operating_unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            customer_number = request.data.get('Customer_Number')
            fecha_vencimiento = request.data.get('Fecha_Vencimiento')
            fecha_creacion = request.data.get('Fecha_Creacion')
            cliente = request.data.get('Clientes')
            # documentos = request.data.getlist('Documentos')  # Obtener múltiples archivos del campo `documentos`
            documentos2 = request.FILES.getlist('Documentos')

            if CertificadoOrigen.objects.filter(
                    Q(Customer_Number=customer_number) & Q(planta_nombre=planta_nombre) & ~Q(id=certificado.id), is_active=True
            ).exclude(id=pk).exists():
                return Responses.error(
                    data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta_nombre}."},
                    status=405
                )

            certificado.Operating_Unit = operating_unit
            certificado.planta_nombre = planta_nombre
            certificado.Customer_Number = customer_number
            certificado.Clientes = cliente
            certificado.Fecha_Creacion = fecha_vencimiento
            certificado.Fecha_Vencimiento = fecha_creacion

            certificado.save()

            serializer = CertificadoOrigenSerializer(certificado)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        certificado = self.get_object(pk)
        if certificado is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        certificado.is_active = False
        certificado.save()
        return Response({"message": "Registro eliminado"}, status=204)


# filtro de certificado por cliente
class DocumentosPorClienteAPIView(APIView):

    def get(self, request, customer_number):
        certificados = CertificadoOrigen.objects.filter(Customer_Number=customer_number)
        documentos = Documento.objects.filter(certificado__in=certificados, is_active=True)

        serializer = DocumentoSerializer(documentos, many=True)
        return Responses.success(data=serializer.data)

    def post(self, request):
        try:
            # Obtener todos los archivos y tipos desde el request
            archivos = request.FILES
            datos = request.POST

            id_certificado = datos.get("id")
            documentos_creados = []

            index = 0
            while True:
                archivo_key = f'Documentos[{index}][archivo]'
                tipo_key = f'Documentos[{index}][tipo]'

                if archivo_key not in archivos:
                    break  # No hay más archivos

                archivo = archivos.get(archivo_key)
                tipo = datos.get(tipo_key)

                doc = Documento.objects.create(
                    certificado_id=id_certificado,
                    documento=archivo,
                    tipo_doc=tipo  # Si tienes un campo "tipo" en el modelo
                )
                documentos_creados.append(doc)
                index += 1

            documentos_serializer = DocumentoSerializer(documentos_creados, many=True)
            return Responses.success(data={
                'documentos': documentos_serializer.data,
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Responses.success(data={'message': f'Error interno del servidor: {str(e)}'},
                                     status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request):
        id = request.data.get('id')
        documento = Documento.objects.get(id=id)
        documentos_activos = Documento.objects.filter(certificado=documento.certificado, is_active=True)

        if documentos_activos.count() == 1:
            return Responses.error(data=
                {"error": "No se puede eliminar el último archivo activo. Debe ser reemplazado."},
                status=405
            )

        if documento is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        documento.is_active = False
        documento.save()
        return Responses.deleted(data={"message": "Registro eliminado"}, status=204)


# documentos por cliente org code/planta
class DocumentosByClientePlantaAPIView(APIView):

    def get(self, request):
        customer_number = request.query_params.get('customer_number')
        Operating_Unit = request.query_params.get('org')

        documentos = DocumentosClientes.objects.filter(Customer_number=customer_number,
                                                       Operating_Unit=Operating_Unit,
                                                       is_active=True)

        serializer = DocumentosClientesSerializer(documentos, many=True)
        return Responses.success(data=serializer.data)


# Catalogo Leyenda
class CatalogoLeyendaAPIView(APIView):

    def get(self, request):
        #Customer_Number = request.query_params.get('customer_number')
        #Operating_Unit = request.query_params.get('org')

        catalogo = CatalogoLeyenda.objects.filter(is_active=True).order_by('id')

        #if Customer_Number is not None and Operating_Unit is not None:
            #certificado = certificado.filter(Customer_Number=Customer_Number, Operating_Unit=Operating_Unit)

        serializer = CatalogoLeyendaSerializer(catalogo, many=True)
        return Responses.success(data=serializer.data, status=200)

    def post(self, request):
        try:
            # Extraer campos principales del request
            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            Customer_Number = request.data.get('Customer_Number')
            ItemPT = request.data.get('ItemPT')
            Leyenda_Comercio = request.data.get('Leyenda_Comercio')
            Clientes = request.data.get('Clientes')
            #documentos2 = request.FILES.getlist('Documentos')

            # Validar campos requeridos
            # if not all([operating_unit, planta_nombre, customer_number, fecha_vencimiento]):
            #     return Responses.error(data={'message': 'Todos los campos principales son requeridos.'},
            #                     status=status.HTTP_400_BAD_REQUEST)

            # if CertificadoOrigen.objects.filter(
            #         Q(Customer_Number=customer_number) & Q(planta_nombre=planta_nombre), is_active=True).exists():
            #     return Responses.error(
            #         data={"detail": f"El Número de Cliente {customer_number} ya existe en la planta {planta_nombre}."},
            #         status=405
            #     )

            # Crear el certificado de origen
            catalogo = CatalogoLeyenda.objects.create(
                Operating_Unit=Operating_Unit,
                planta_nombre=planta_nombre,
                Customer_Number=Customer_Number,
                ItemPT=ItemPT,
                Leyenda_Comercio=Leyenda_Comercio,
                Clientes=Clientes,
            )

            # Serializar y devolver la respuesta
            serializer = CatalogoLeyendaSerializer(catalogo)
            return Responses.success(data=serializer.data
            , status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'message': f'Error interno del servidor: {str(e)}'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CatalogoLeyendaDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return CatalogoLeyenda.objects.get(pk=pk, is_active=True)
        except CatalogoLeyenda.DoesNotExist:
            return None

    def get(self, request, pk):
        catalogo = self.get_object(pk)
        if catalogo is None:
            return Responses.error(data={"error": "Registro no encontrado"}, status=404)
        serializer = CatalogoLeyendaSerializer(catalogo)
        return Responses.success(data=serializer.data, status=200)

    def put(self, request, pk):
        try:
            catalogo = self.get_object(pk)
            if catalogo is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            Operating_Unit = request.data.get('Operating_Unit')
            planta_nombre = request.data.get('planta_nombre')
            Customer_Number = request.data.get('Customer_Number')
            ItemPT = request.data.get('ItemPT')
            Leyenda_Comercio = request.data.get('Leyenda_Comercio')
            # documentos = request.data.getlist('Documentos')  # Obtener múltiples archivos del campo `documentos`
            #documentos2 = request.FILES.getlist('Documentos')

            catalogo.Operating_Unit = Operating_Unit
            catalogo.planta_nombre = planta_nombre
            catalogo.Customer_Number = Customer_Number
            catalogo.ItemPT = ItemPT
            catalogo.Leyenda_Comercio = Leyenda_Comercio

            catalogo.save()

            serializer = CatalogoLeyendaSerializer(catalogo)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        catalogo = self.get_object(pk)

        if catalogo is None:
            return Responses.deleted(data={"error": "Registro no encontrado"},
                                     status=404)

        catalogo.is_active = False
        catalogo.save()
        return Response({"message": "Registro eliminado"}, status=204)


# encabezado embarque
class EncabezadoEmbarqueAPIView(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio')
            estatus = request.query_params.get('estatus')
            wh = request.query_params.get('wh')
            customer_number = request.query_params.get('customer_number')
            fecha_inicio_str = request.query_params.get('fecha_inicio')
            fecha_fin_str = request.query_params.get('fecha_fin')

            nomina = request.query_params.get('nomina')

            if not CustomUser1.objects.filter(NoNomina=nomina, is_active=True).exists():
                return Responses.error(data={'msg': 'La nomina ingresada no existe'}, status=405)

            #usuario = CustomUser1.objects.get(NoNomina=nomina, is_active=True)
            plantas_usuario_id = list(PlantasUsuario.objects.filter(NoNomina=nomina, is_active=True).values_list('ClavePlanta_id', flat=True))

            plantas_clave = list(Planta.objects.filter(id__in=plantas_usuario_id).values_list('ClavePlanta', flat=True))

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

            encabezado = EncabezadoEmbarque.objects.filter(is_active=True, planta__in=plantas_clave).order_by('-fecha_creacion')

            if fecha_inicio and fecha_fin:
                encabezado = encabezado.filter(fecha_creacion__range=[fecha_inicio, fecha_fin])

            if folio is not None and folio != '':
                encabezado = encabezado.filter(folio=folio)

            if estatus is not None:
                encabezado = encabezado.filter(estatus_id=estatus)

            if wh is not None:
                encabezado = encabezado.filter(warehouse=wh)

            if customer_number is not None:
                encabezado = encabezado.filter(customer_number=customer_number)

            serializer = EncabezadoEmbarqueSerializer(encabezado, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            billTo = request.data.get('billTo')
            customer = request.data.get('customer')
            customer_number = request.data.get('customer_number')
            exportacion = request.data.get('exportacion')
            incoterm = request.data.get('incoterm')
            ordenC = request.data.get('ordenC')
            pedido = request.data.get('pedido')
            planta = request.data.get('planta') # clave planta
            sales_rep = request.data.get('sales_rep')
            shipTo = request.data.get('shipTo')
            warehouse = request.data.get('warehouse')
            nomina = request.data.get('create_by')
            tipo_pedido = request.data.get('tipo')
            bandera = None

            if ClienteContenedores.objects.filter(Customer_Number=customer_number, Operating_Unit=warehouse,
                                                                  is_active=True, Container=True).exists():
                bandera = 'C'
            elif FacturacionEmpaque.objects.filter(Customer_Number=customer_number, Operating_Unit=warehouse,
                                                   is_active=True, Facturation=True).exists():
                bandera = 'F'

            # Crear un nuevo registro
            embarque = EncabezadoEmbarque.objects.create(
                billTo=billTo,
                customer=customer,
                customer_number=customer_number,
                exportacion=exportacion,
                incoterm=incoterm,
                ordenC=ordenC,
                pedido=pedido,
                planta=planta,
                sales_rep=sales_rep,
                shipTo=shipTo,
                warehouse=warehouse,
                create_by=nomina,
                tipo_pedido = tipo_pedido,
                estatus_id=1,
                bandera=bandera
            )

            serializer = EncabezadoEmbarqueSerializer(embarque)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class EncabezadoEmbarqueDetailView(APIView):

    def get_object(self, folio):
        # Cambia el nombre del parámetro pk a folio
        try:
            # Buscar el registro de embarque por su folio en lugar de la pk
            return EncabezadoEmbarque.objects.get(folio=folio)
        except EncabezadoEmbarque.DoesNotExist:
            raise Http404

    def put(self, request, folio):
        try:
            embarque = self.get_object(folio)

            if not embarque:
                return Response({'message': 'Embarque no encontrado.'}, status=404)

            # Actualizar los campos del modelo
            embarque.sello = request.data.get('sello', embarque.sello)
            embarque.transporte_id = request.data.get('transporte', embarque.transporte_id)

            embarque.num_realese = request.data.get('num_realese', embarque.num_realese)
            embarque.caja = request.data.get('caja', embarque.caja)
            embarque.LO_reference = request.data.get('LO_reference', embarque.LO_reference)
            embarque.pais = request.data.get('pais', embarque.pais)
            embarque.observaciones = request.data.get('observaciones', embarque.observaciones)

            if embarque.estatus_id == 1:
                # detonar layout
                inserts = layout_insert_query(embarque)
                if inserts['success']:
                    embarque.estatus_id = 2
                elif  inserts['error']:
                    return Responses.error(data={'msg': 'Ocurrio un error, verifique la información.'}, status=405)

            # Guardar los cambios
            embarque.save()

            # Serializar y devolver la respuesta
            serializer = EncabezadoEmbarqueSerializer(embarque)
            return Responses.updated(data=serializer.data, status=200)
        except Exception as e:
            print(e)
            return Response({'message': 'Error en el servicio', 'details': str(e)}, status=500)


class CancelarEmbarqueView(APIView):

    def get_object(self, folio):
        # Cambia el nombre del parámetro pk a folio
        try:
            # Buscar el registro de embarque por su folio en lugar de la pk
            return EncabezadoEmbarque.objects.get(folio=folio)
        except EncabezadoEmbarque.DoesNotExist:
            raise Http404

    def put(self, request, folio):
        try:
            embarque = self.get_object(folio)

            if not embarque:
                return Response({'message': 'Embarque no encontrado.'}, status=404)

            # Cancelar embarque
            embarque.estatus_id = 5

            # Guardar los cambios
            embarque.save()

            # Serializar y devolver la respuesta
            serializer = EncabezadoEmbarqueSerializer(embarque)
            return Responses.updated(data=serializer.data, status=200)
        except Exception as e:
            print(e)
            return Response({'message': 'Error en el servicio', 'details': str(e)}, status=500)

class EncabezadoEmbarqueStdpackAPIView(APIView):

    def put(self, request, folio):
        try:
            if not EncabezadoEmbarque.objects.filter(folio=folio, is_active=True).exists():
                return Responses.error(data={'msg': 'El folio ingresado no existe.'}, status=405)

            embarque = EncabezadoEmbarque.objects.get(folio=folio, is_active=True)

            # Actualizar los campos del modelo
            embarque.stdpack = request.data.get('stdpack', embarque.stdpack)
            embarque.confirm_std = request.data.get('confirm_std', embarque.confirm_std)

            # Guardar los cambios
            embarque.save()

            # Serializar y devolver la respuesta
            serializer = EncabezadoEmbarqueSerializer(embarque)
            return Responses.updated(data=serializer.data, status=200)
        except Exception as e:
            print(e)
            return Response({'message': 'Error en el servicio', 'details': str(e)}, status=500)



class EncabezadoConfEmpAPIView(APIView):

    def put(self, request, folio):
        try:
            if not EncabezadoEmbarque.objects.filter(folio=folio, is_active=True).exists():
                return Responses.error(data={'msg': 'El folio ingresado no existe.'}, status=405)

            embarque = EncabezadoEmbarque.objects.get(folio=folio, is_active=True)

            # Actualizar los campos del modelo
            embarque.confEmp = request.data.get('confEmp', embarque.confEmp)

            # Guardar los cambios
            embarque.save()

            # Serializar y devolver la respuesta
            serializer = EncabezadoEmbarqueSerializer(embarque)
            return Responses.updated(data=serializer.data, status=200)
        except Exception as e:
            print(e)
            return Response({'message': 'Error en el servicio', 'details': str(e)}, status=500)


# ItemQR
class ItemQRAPIView(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio', '').strip()
            item = ItemQR.objects.filter(is_active=True).order_by('id')

            if folio is not None and folio != '':
                item = item.filter(folio=folio)

            serializer = ItemQRSerializer(item, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            folio = request.data.get('folio')
            folio_qr = request.data.get('folio_qr')
            parte = request.data.get('parte')
            cantidad = request.data.get('cantidad')
            fecha = request.data.get('fecha')

            # CREACIÓN NORMAL
            itemqr = ItemQR.objects.create(
                folio=folio,
                folio_qr=folio_qr,
                parte=parte,
                cantidad=cantidad,
                fecha=fecha,
            )

            serializer = ItemQRSerializer(itemqr)
            return Responses.success(data=serializer.data)

        except Exception as e:
            print(e)
            return Responses.error(
                data={'msg': 'Error en el servicio', 'ex': str(e)},
                status=500
            )

    def delete(self, request):
        try:
            folio = request.query_params.get('folio')
            folio_qr = request.query_params.get('folio_qr')
            parte = request.query_params.get('parte')

            # Validar que al menos uno venga
            if not any([folio, folio_qr, parte]):
                return Responses.error(
                    data={'msg': 'Debe enviar al menos un parámetro (folio, folio_qr o parte)'},
                    status=400
                )

            filters = {}

            if folio:
                filters['folio'] = folio.strip()
            if folio_qr:
                filters['folio_qr'] = folio_qr.strip()
            if parte:
                filters['parte'] = parte.strip()

            # 🔥 IMPORTANTE: primero filtras por coincidencia, luego excluyes los ya desactivados
            items = ItemQR.objects.filter(**filters, is_active=True)

            if not items.exists():
                return Responses.error(
                    data={'msg': 'No hay registros activos que coincidan para desactivar'},
                    status=404
                )

            count = items.count()

            # Solo desactiva los activos que coinciden
            items.update(is_active=False)

            return Responses.success(
                data={'msg': f'{count} registros desactivados correctamente'}
            )

        except Exception as e:
            print(e)
            return Responses.error(
                data={'msg': 'Error en el servicio', 'ex': str(e)},
                status=500
            )
class ItemQRDetailAPIView(APIView):
    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return ItemQR.objects.get(pk=pk, is_active=True)
        except ItemQR.DoesNotExist:
            return None

    def delete(self, request, pk):
        item = self.get_object(pk)
        if item is None:
            return Responses.deleted(data={"error": "Registro no encontrado"}, status=404)
        item.is_active = False
        item.save()
        return Response({"message": "Registro eliminado"}, status=204)


# items de embarque

class DetalleEmbarqueAPIView(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio', '').strip()
            detalle = DetalleEmbarque.objects.filter(is_active=True).order_by('id')

            if folio is not None and folio != '':
                get_encabezado = EncabezadoEmbarque.objects.get(folio=folio)
                detalle = detalle.filter(folio=folio)

                if detalle.filter(folio=folio, disponibilidad=False).exclude(tipo='S').exists():
                   get_encabezado.estatus_id = 6
                   get_encabezado.save()
                elif get_encabezado.estatus_id == 6:
                    get_encabezado.estatus_id = 1
                    get_encabezado.save()


            serializer = DetalleEmbarqueSerializer(detalle, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            # Obtener los datos del request
            folio = request.data.get('folio')
            cantidad = request.data.get('cantidad')
            comentarios = request.data.get('comentarios')
            disponibilidad = request.data.get('disponibilidad')
            subinventario = request.data.get('subinventary')
            locator = request.data.get('locator')
            parte = request.data.get('parte')
            is_active = request.data.get('is_active', True)
            tipo = request.data.get('tipo')
            bandera = request.data.get('bandera')
            descripcion = request.data.get('descripcion')
            peso = request.data.get('peso')
            um = request.data.get('um')
            itemEmb = request.data.get('itemEmb')
            cantidadStd = request.data.get('cantidadStd')
            precio = request.data.get('precio')

            # Validar si ya existe una parte con el mismo folio
            if DetalleEmbarque.objects.filter(folio=folio, parte=parte, tipo='I').exists():
                return Responses.error(data={'msg': 'La parte ya está registrada para este folio.'}, status=405)

            # Crear un nuevo registro en DetalleEmbarque
            detalle_embarque = DetalleEmbarque.objects.create(
                folio=folio,
                cantidad=cantidad,
                comentarios=comentarios,
                disponibilidad=disponibilidad,
                locator=locator,
                parte=parte,
                is_active=is_active,
                subinventary=subinventario,
                tipo=tipo,
                bandera=bandera,
                descripcion=descripcion,
                peso=peso,
                um=um,
                itemEmb=itemEmb,
                cantidadStd=cantidadStd,
                precio=precio
            )

            # Serializar el objeto creado
            serializer = DetalleEmbarqueSerializer(detalle_embarque)

            # Devolver una respuesta exitosa
            return Responses.success(
                data=serializer.data,
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            # Manejo de errores
            print(e)
            return Responses.error(
                data={"message": "Error en el servicio.", "details": str(e)},
                status=500,
            )


class DetalleEmbarqueDetailAPIView(APIView):

    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return DetalleEmbarque.objects.get(pk=pk, is_active=True)
        except DetalleEmbarque.DoesNotExist:
            return None

    def put(self, request, pk):
        try:
            detalle = self.get_object(pk)
            if detalle is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            # Actualizar los campos existentes y los nuevos campos
            detalle.cantidad = request.data.get('cantidad', detalle.cantidad)
            detalle.comentarios = request.data.get('comentarios', detalle.comentarios)
            detalle.disponibilidad = request.data.get('disponibilidad', detalle.disponibilidad)
            detalle.locator = request.data.get('locator', detalle.locator)
            detalle.parte = request.data.get('parte', detalle.parte)
            detalle.subinventary = request.data.get('subinventary', detalle.subinventary)
            detalle.tipo = request.data.get('tipo', detalle.tipo)
            detalle.bandera = request.data.get('bandera', detalle.bandera)
            detalle.descripcion = request.data.get('descripcion', detalle.descripcion)
            detalle.peso = request.data.get('peso', detalle.peso)
            detalle.um = request.data.get('um', detalle.um)
            detalle.itemEmb = request.data.get('itemEmb', detalle.itemEmb)
            detalle.cantidadStd = request.data.get('cantidadStd', detalle.cantidadStd)
            detalle.precio = request.data.get('precio', detalle.precio)

            detalle.save()

            serializer = DetalleEmbarqueSerializer(detalle)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class MotivosFotografiaAPIView(APIView):

    def get(self, request):
        try:
            #folio = request.query_params.get('folio', '').strip()
            motivo = MotivosFotografia.objects.filter(is_active=True).order_by('id')

            # if folio is not None and folio != '':
            #     detalle = detalle.filter(folio=folio)

            serializer = MotivosFotografiaSerializer(motivo, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            # Obtener los datos del request
            motivo = request.data.get('motivo')

            # Crear un nuevo registro en DetalleEmbarque
            motivo_fotografia = MotivosFotografia.objects.create(
                motivo=motivo,
            )

            # Serializar el objeto creado
            serializer = MotivosFotografiaSerializer(motivo_fotografia)

            # Devolver una respuesta exitosa
            return Responses.success(
                data=serializer.data,
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            # Manejo de errores
            print(e)
            return Responses.error(
                data={"message": "Error en el servicio.", "details": str(e)},
                status=500,
            )


class FotografiaListAPIView(APIView):

    def get(self, request):
        try:
            folio = request.query_params.get('folio', '').strip()
            adjunto = Fotografia.objects.filter(is_active=True).order_by('id')

            if folio:
                adjunto = adjunto.filter(folio=folio)

            serializer = FotografiaSerializer(adjunto, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            folio = request.data.get('folio')
            id_motivo = request.data.get('id_motivo', None)
            archivo = request.FILES.get('archivo')  # Obtener todos los archivos
            create_by = request.data.get('create_by')

            fotografia = Fotografia.objects.create(folio=folio,
                                                   motivo_id=id_motivo,
                                                   archivo=archivo,
                                                   create_by=create_by
                                                   )

            serializer = FotografiaSerializer(fotografia)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class FotografiaDetailAPIView(APIView):

    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return Fotografia.objects.get(pk=pk, is_active=True)
        except Fotografia.DoesNotExist:
            return None

    def put(self, request, pk):
        try:
            foto = self.get_object(pk)
            if foto is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            if foto.archivo:
                old_file_path = foto.archivo.path
                if os.path.exists(old_file_path):
                    os.remove(old_file_path)

            # Serializar los datos y actualizar el registro
            serializer = FotografiaSerializer(foto, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Responses.updated(data=serializer.data)

        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)

    def delete(self, request, pk):
        try:
            foto = self.get_object(pk)
            if foto is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            foto.is_active = False
            foto.save()

            serializer = FotografiaSerializer(foto)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


# archivos vigilancia
class FileVigilanciaListAPIView(APIView):

    def get(self, request):
        try:
            # folio
            folio = request.query_params.get('folio')
            # motivos
            motivos_list = MotivosFotografia.objects.filter(submodulo='Vigilancia', is_active=True).values_list('id', flat=True)

            # submodulo igual vigilancia
            adjunto = Fotografia.objects.filter(is_active=True, motivo_id__in=motivos_list, folio=folio).order_by('id')

            serializer = FotografiaSerializer(adjunto, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})



class InformacionDocumentosListAPIView(APIView):

    def get(self, request):
        try:
            embarque = request.query_params.get('embarque', '').strip()
            info = InformacionDocumentos.objects.filter().order_by('id')

            if embarque:
                info = info.filter(embarque=embarque)

            serializer = InfomarcionDocumentosSerializer(info, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            #folio = request.data.get('folio')
            embarque = request.data.get('embarque', None) # folio
            tipo = request.data.get('tipo')
            scac = request.data.get('scac')
            transportista = request.data.get('transportista')
            transporte = request.data.get('transporte')
            unidad = request.data.get('unidad')
            caja = request.data.get('caja')
            trailer = request.data.get('trailer')
            stdpack = request.data.get('stdpack')
            std = request.data.get('std')
            separadores = request.data.get('separadores')
            tarima = request.data.get('tarima')
            placas = request.data.get('placas')
            fraccion = request.data.get('fraccion')
            pitex = request.data.get('pitex')

            if InformacionDocumentos.objects.filter(embarque=embarque).exists():
                return Responses.error(data={'msg': 'El folio ingresado ya se encuentra registrado.'}, status=405)

            informacion = InformacionDocumentos.objects.create(
                                            embarque=embarque,
                                            tipo=tipo,
                                            scac=scac,
                                            transportista=transportista,
                                            transporte=transporte,
                                            unidad=unidad,
                                            trailer=trailer,
                                            stdpack=stdpack,
                                            caja=caja,
                                            std=std,
                                            separadores=separadores,
                                            tarima=tarima,
                                            placas=placas,
                                            fraccion=fraccion,
                                            pitex=pitex
            )

            serializer = InfomarcionDocumentosSerializer(informacion)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': str(e)})


class InformacionDocumentosDetailAPIView(APIView):

    # Métodos para un registro específico
    def get_object(self, pk):
        try:
            return InformacionDocumentos.objects.get(pk=pk)
        except InformacionDocumentos.DoesNotExist:
            return None

    def put(self, request, pk):
        try:
            info = self.get_object(pk)
            if info is None:
                return Responses.error(data={"error": "Registro no encontrado"}, status=404)

            info.embarque = request.data.get('embarque', info.embarque)
            info.tipo = request.data.get('tipo', info.tipo)
            info.scac = request.data.get('scac', info.scac)
            info.transportista = request.data.get('transportista', info.transportista)
            info.transporte = request.data.get('transporte', info.transporte)
            info.unidad = request.data.get('unidad', info.unidad)
            info.caja = request.data.get('caja', info.caja)
            info.trailer = request.data.get('trailer', info.trailer)
            info.stdpack = request.data.get('stdpack', info.stdpack)
            info.std = request.data.get('std', info.std)
            info.separadores = request.data.get('separadores', info.separadores)
            info.tarima = request.data.get('tarima', info.tarima)
            info.confirmado = request.data.get('confirmado', info.confirmado)
            info.placas = request.data.get('placas', info.placas)
            info.fraccion = request.data.get('fraccion', info.fraccion)
            info.pitex = request.data.get('pitex', info.pitex)

            info.save()

            serializer = InfomarcionDocumentosSerializer(info)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            # Manejo de errores generales
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


class ListFilesFacturaXMLAPIView(APIView):

    def get(self, request):
        folio = request.query_params.get("folio", "")  # Parámetro de subdirectorio basado en el folio

        if not folio:
            return Responses.error(data={"error": "Folio no proporcionado"}, status=405)

        # Construir la ruta completa usando el folio proporcionado en el directorio de facturas
        directory_path = os.path.join(settings.FACTURAS_DIRECTORY, folio)

        # Validar que el directorio existe
        if not os.path.exists(directory_path) or not os.path.isdir(directory_path):
            return Responses.error(data={"error": "El directorio no existe"}, status=405)

        # Listar archivos en la carpeta con su URL accesible
        try:
            archivos = [
                {
                    "nombre": archivo,
                    "url": f"{settings.FACTURAS_URL}{folio}/{archivo}"  # Generar la URL relativa
                }
                for archivo in os.listdir(directory_path)
                if os.path.isfile(os.path.join(directory_path, archivo))
            ]
            return Responses.success(data={"archivos": archivos}, status=status.HTTP_200_OK)
        except Exception as e:
            return Responses.error(data={"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class NotificacionEmbarque(APIView):

    def post(self, request):
        try:
            folio = request.data.get('folio')
            asunto = f'Información del Embarque con Folio - {folio}'
            # Buscar  perfiles Embarques y Coordinador de Embarques
            correos_list = []
            usuarios_list = list(CustomUser1.objects.filter(perfil_id__in=(7, 24)).values_list('email', flat=True))

            if not EncabezadoEmbarque.objects.filter(folio=folio, is_active=True).exists():
                return Responses.error(data={'msg': 'El folio ingresado no existe.'}, status=405)

            get_encabezado = EncabezadoEmbarque.objects.get(folio=folio, is_active=True)
            get_detalle = DetalleEmbarque.objects.filter(folio=folio, is_active=True)
            get_info_transporte = InformacionDocumentos.objects.get(embarque=folio)

            encabezado_data = {
                'folio': get_encabezado.folio,
                'estatus': get_encabezado.estatus.nombre,
                'billTo': get_encabezado.billTo,
                'customer': get_encabezado.customer,
                'exportacion': get_encabezado.exportacion,
                'incoterm': get_encabezado.incoterm,
                'ordenC': get_encabezado.ordenC,
                'pedido': get_encabezado.pedido,
                'planta': get_encabezado.planta,
                'sales_rep': get_encabezado.sales_rep,
                'shipTo': get_encabezado.shipTo,
                'tipo_pedido': get_encabezado.tipo_pedido,
                'warehouse': get_encabezado.warehouse,
                'fecha_creacion': get_encabezado.fecha_creacion,
                'sello': get_encabezado.sello,
                'transporte': get_encabezado.transporte.Transportista,
                'num_realese': get_encabezado.num_realese,
                'caja': get_encabezado.caja,
                'LO_reference': get_encabezado.LO_reference
            }
            info_transporte_data = {
                'tipo': get_info_transporte.tipo,
                'scac': get_info_transporte.scac,
                'transportista': get_info_transporte.transportista,
                'transporte': get_info_transporte.transporte,
                'unidad': get_info_transporte.unidad,
                'caja': get_info_transporte.caja,
                'trailer': get_info_transporte.trailer
            }
            detalles_data = [{'parte': d.parte, 'cantidad': d.cantidad, 'descripcion': d.descripcion} for d in
                             get_detalle]

            # Obtener las fotografías del embarque
            fotos_embarque = Fotografia.objects.filter(folio=folio, is_active=True)
            archivos_adjuntos = [foto.archivo.path for foto in fotos_embarque if foto.archivo]

            for usuario in usuarios_list:
                mensaje_html = render_to_string('notificacion_embarque.html', {
                    'folio': folio,
                    'encabezado_obj': encabezado_data,
                    'detalle_embarque': detalles_data,
                    'info_transporte': info_transporte_data
                })

                mensaje_texto = strip_tags(mensaje_html)

                send_mail_with_attachments(
                    asunto, mensaje_texto, 'carlosalmaras850@gmail.com',
                    [usuario], html_message=mensaje_html,
                    attachments=archivos_adjuntos
                )

            return Responses.success()
        except Exception as e:
            return Responses.error(data={f"Error en el servicio email: {str(e)}"}, status=500)


def enviar_notificacion_embarque(folio):
    try:

        if not EncabezadoEmbarque.objects.filter(folio=folio, is_active=True).exists():
            return {'status': 'error', 'message': 'El folio ingresado no existe.', 'code': 405}

        get_encabezado = EncabezadoEmbarque.objects.get(folio=folio, is_active=True)
        get_detalle = DetalleEmbarque.objects.filter(folio=folio, is_active=True)
        get_info_transporte = InformacionDocumentos.objects.get(embarque=folio)

        usuario_planta = list(PlantasUsuario.objects.filter( id_perfil__in=(7, 24), is_active=True, ClavePlanta__ClavePlanta=get_encabezado.planta ).values_list('NoNomina', flat=True))

        # Buscar  perfiles Embarques y Coordinador de Embarques
        usuarios_list = list(CustomUser1.objects.filter(NoNomina__in=usuario_planta).values_list('email', flat=True))

        encabezado_data = {
            'folio': get_encabezado.folio,
            'estatus': get_encabezado.estatus.nombre,
            'billTo': get_encabezado.billTo,
            'customer': get_encabezado.customer,
            'exportacion': get_encabezado.exportacion,
            'incoterm': get_encabezado.incoterm,
            'ordenC': get_encabezado.ordenC,
            'pedido': get_encabezado.pedido,
            'planta': get_encabezado.planta,
            'sales_rep': get_encabezado.sales_rep,
            'shipTo': get_encabezado.shipTo,
            'tipo_pedido': get_encabezado.tipo_pedido,
            'warehouse': get_encabezado.warehouse,
            'fecha_creacion': get_encabezado.fecha_creacion,
            'sello': get_encabezado.sello,
            'transporte': get_encabezado.transporte.Transportista,
            'num_realese': get_encabezado.num_realese,
            'caja': get_encabezado.caja,
            'LO_reference': get_encabezado.LO_reference
        }

        info_transporte_data = {
            'tipo': get_info_transporte.tipo,
            'scac': get_info_transporte.scac,
            'transportista': get_info_transporte.transportista,
            'transporte': get_info_transporte.transporte,
            'unidad': get_info_transporte.unidad,
            'caja': get_info_transporte.caja,
            'trailer': get_info_transporte.trailer
        }

        detalles_data = [{'parte': d.parte, 'cantidad': d.cantidad, 'descripcion': d.descripcion} for d in get_detalle]
        fotos_embarque = Fotografia.objects.filter(folio=folio, is_active=True)
        archivos_adjuntos = [foto.archivo.path for foto in fotos_embarque if foto.archivo]

        asunto = f'Información del Embarque con Folio - {folio}'

        for usuario in usuarios_list:
            mensaje_html = render_to_string('notificacion_embarque.html', {
                'folio': folio,
                'encabezado_obj': encabezado_data,
                'detalle_embarque': detalles_data,
                'info_transporte': info_transporte_data
            })

            mensaje_texto = strip_tags(mensaje_html)

            send_mail_with_attachments(
                asunto, mensaje_texto, 'carlosalmaras850@gmail.com',
                [usuario], html_message=mensaje_html,
                attachments=archivos_adjuntos
            )

        return {'status': 'success'}
    except Exception as e:
        return {'status': 'error', 'message': str(e), 'code': 500}


# Cambio de estatus por embarque global  Pendiente de revisar (detonar correo)
class UpdateEstatusEmbarquesAPIView(APIView):

    def put(self, request):
        try:
            folio = request.data.get('folio')
            estatus = request.data.get('estatus')

            if not EncabezadoEmbarque.objects.filter(folio=folio).exists():
                return Responses.error(data={'msg': 'El folio ingresado no existe.'}, status=405)

            encabezado_embarque = EncabezadoEmbarque.objects.get(folio=folio)

            # estatus = EstatusEmbarques.objects.get(id=3)
            encabezado_embarque.estatus_id = estatus
            encabezado_embarque.save()

            if encabezado_embarque.estatus_id == 3:

                # enviar correo
                notificacion_resultado = enviar_notificacion_embarque(folio)

                if notificacion_resultado.get('status') == 'error':
                    return Responses.error(data={'msg': notificacion_resultado.get('message')},
                                           status=notificacion_resultado.get('code', 500))

            serializer = EncabezadoEmbarqueSerializer(encabezado_embarque)
            return Responses.updated(data=serializer.data)
        except Exception as e:
            return Responses.error(data={'message': f'Error interno del servidor: {str(e)}'}, status=500)


#Reportes Embarques Agregar Métodos

class FileView(APIView):

    def get(self, request, *args, **kwargs):
        # Obtener los parámetros de consulta
        tipo = request.query_params.get('tipo')
        project_base_directory = settings.BASE_DIR

        if tipo == 'camion':

             file_path = os.path.join(project_base_directory, 'Embarques', 'static', 'transp.png')

        # Determinar el tipo MIME del archivo
        mime_type, _ = mimetypes.guess_type(file_path)

        # Devuelve el archivo como una respuesta
        return FileResponse(open(file_path, 'rb'), content_type=mime_type, filename=os.path.basename(file_path))


class GenerarReporteAPIView(APIView):

    def get(self, request, folio):
        try:
            if not EncabezadoEmbarque.objects.filter(folio=folio, is_active=True).exists():
                return Responses.error(data={'msg': f'El folio: {folio} ingresado no existe.'}, status=405)

            # Consultar la orden de salida
            embarque = EncabezadoEmbarque.objects.get(folio=folio)

            # Renderizar el HTML con los datos obtenidos
            html_content = render_to_string('bill_of_lading.html', {
                'no_embarque': embarque.folio,
            })

            return HttpResponse(html_content, content_type="text/html")

        except Exception as e:
            return Response({"error": str(e)}, status=500)


# Consulta Pedido de Venta
def get_oracle_data(request):
    # Obtener el parámetro 'order_number' desde el query param
    order_number = request.GET.get('folio')

    if not order_number:
        return JsonResponse({'estatus': 'error', 'message': 'El parámetro folio es obligatorio'}, status=400)

    # Crear el DSN con el SID correcto (en este caso, EBSP)
    dsn = cx_Oracle.makedsn(DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], sid=DATABASE_CONFIG['sid'])
    connection = None
    try:
        # Conectar a la base de datos
        connection = cx_Oracle.connect(user=DATABASE_CONFIG['username'], password=DATABASE_CONFIG['password'], dsn=dsn)

        # Crear un cursor y ejecutar la consulta para contar las líneas de la orden
        cursor = connection.cursor()

        # Consulta para verificar si la orden de compra existe
        #query = "SELECT COUNT(*) FROM XXGQ.XXGQ_PO_LINES_V WHERE ORDER_NUMBER = :order_number"
        query = """
                   select * from APPS.XXGQ_INV_DCTO_EMBARQUE where SHIPPING_NUMBER =  :order_number
               """

        cursor.execute(query, [order_number])

        # Obtener el resultado
        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]  # Nombres de columnas

        # Formatear los resultados como una lista de diccionarios
        data = [dict(zip(columns, row)) for row in result]

        if data.__len__() == 0:
            return JsonResponse({'data': data, 'status': 405, 'message': 'No se encontro el número de pedido de venta.'})
        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()


def generar_reporte(request, folio, tipo, nomina):
    url_api_pruebas = 'http://198.19.180.96:8080'
    #url_api_pruebas = 'https://test-salidamaterial.questum.net:8070'

    data_encabezado_embarque = {'data': {}} #Encabezado Embarque
    data_items_embarque = {'data':{}} #Items QR
    data_detalle_embarque = {'data': {}} #Detalle Items
    data_transporte_embarque = {'data': {}} #Transportista Embarque
    data_oracle_info = {'data':{}} #Información Oracle
    data_incoterm_cliente = {'data': {}}

    data_oracle = []
    # total items oracle
    total_peso_neto = 0
    # total items empaque items
    total_neto_emp = 0
    # CANT TOTAL PIEZAS
    cant_tot_piezas = 0
    # LEYENDAS
    leyendas = []

    items_carta_factura = []
    total_carta_factura = 0
    fraccion = None
    descripcion_list_oracle = []
    try:
        # Obtener Encabezado Embarque
        url = f'{url_api_pruebas}/Embarques/encabezado-embarque/?folio={folio}&nomina={nomina}'
        response = requests.get(url)
        data_encabezado_embarque = response.json()

        # Obtener Items QR Embarque
        url = f'{url_api_pruebas}/Embarques/item-qr/?folio={folio}'
        response = requests.get(url)
        data_items_embarque = response.json()

        # Obtener Detalle Embarque
        url = f'{url_api_pruebas}/Embarques/detalle-embarque/?folio={folio}'
        response = requests.get(url)
        data_detalle_embarque = response.json()

        # Obtener Transportista Embarque
        url = f'{url_api_pruebas}/Embarques/info-documentos/?embarque={folio}'
        response = requests.get(url)
        data_transporte_embarque = response.json()

        # Obtener info Oracle
        url = f'{url_api_pruebas}/Embarques/get-oracle-data/?folio={folio}'
        response = requests.get(url)
        data_oracle_info = response.json()
        #print(data_oracle_info.get('data', []))

        # global var
        org_code = data_encabezado_embarque.get('data')[0].get('warehouse')
        customer_number = data_encabezado_embarque.get('data')[0].get('customer_number')
        bandera = data_encabezado_embarque.get('data')[0].get('bandera')
        detalle = data_detalle_embarque.get('data', [])

        # get incoterm cliente destino
        url = f'{url_api_pruebas}/Embarques/incoterms/?wh={org_code}&customer_number={customer_number}'
        response = requests.get(url)
        data_incoterm_cliente = response.json()

        # get incoterm cliente destino
        url = f'{url_api_pruebas}/Embarques/incoterms/?wh={org_code}&customer_number={customer_number}'
        response = requests.get(url)
        data_incoterm_cliente = response.json()

        # total items oracle
        total_peso_neto = 0
        # total items empaque items
        total_neto_emp = 0
        #CANT TOTAL PIEZAS
        cant_tot_piezas = 0

        leyendas = []

        item = data_detalle_embarque.get('data', [])[0]

        # Obtener Cliente
        url = f'{url_api_pruebas}/Embarques/clientes/?org_code={org_code}&customer_number={customer_number}'
        response = requests.get(url)
        data_cliente = response.json().get('data', [])

        # datos del proveedor
        # url = f'{url_api_pruebas}/Embarques/proveedores/?wh={org_code}&customer_number={customer_number}&proceso={item.get("parte")}'
        # response = requests.get(url)
        data_prov = {}
        for item in data_detalle_embarque.get('data', []):
            proveedor = Proveedor.objects.filter(is_active=True).order_by('id')
            if proveedor.filter(
                clientes__Operating_Unit=org_code,
                clientes__Customer_number=customer_number,
                clientes__procesos__Items__icontains=item.get('parte'),
                clientes__is_active=True,
                clientes__procesos__is_active=True
            ).exists():

                data_prov = proveedor.filter(
                    clientes__Operating_Unit=org_code,
                    clientes__Customer_number=customer_number,
                    clientes__procesos__Items__icontains=item.get('parte'),
                    clientes__is_active=True,
                    clientes__procesos__is_active=True
                ).first()


        consecutivo = 1

        items_agregados = []
        # total carta factura
        items_carta_factura = []
        total_carta_factura = 0

        # Informacion Documentos
        info_documentos = InformacionDocumentos.objects.filter(embarque=folio)

        if len(info_documentos) > 0:
            fraccion = info_documentos[0].fraccion

        # items para carta factura
        for item in detalle:
            bultos = DetalleEmbarque.objects.filter(folio=data_encabezado_embarque.get('data')[0].get('folio'),
                                                    is_active=True, bandera='C', parte= item.get('parte')).exclude(tipo='I').count()

            if item.get('tipo') != 'I' and item.get('bandera') != 'F':
                data_item = {
                    "consecutivo": consecutivo,
                    "parte": item.get('parte'),
                    "cantidad": item.get('cantidad'),
                    "descripcion": item.get('descripcion'),
                    "pais": data_encabezado_embarque.get('data')[0].get('pais'),
                    "um": item.get('um') if item.get('um') is not None else '',
                    "peso_bruto": round(float(item.get('cantidad')), 2) * round(float(item.get('peso')) , 2) if item.get('peso') != 0 else 0,
                    "precio": item.get('precio') if item.get('precio') is not None else 0,
                    "bultos": bultos,
                    "subtotal": round(float(item.get('cantidad')), 2) * round(float(item.get('precio')) , 2) if item.get('precio') is not None else 0
                }
                total_carta_factura += data_item.get('subtotal')
                # obtener el item repetido y actualizar el peso y cantidad
                if item.get('parte') in items_agregados:
                    #total = total + items_carta_factura[ items_agregados.index(item.get('parte')) ]['subtotal']

                    items_carta_factura[ items_agregados.index(item.get('parte')) ]['cantidad'] += data_item.get('cantidad')
                    items_carta_factura[ items_agregados.index(item.get('parte')) ]['peso_bruto'] += data_item.get('peso_bruto')
                    items_carta_factura[ items_agregados.index(item.get('parte')) ]['subtotal'] += data_item.get('subtotal')

                if item.get('parte') not in items_agregados:
                    items_agregados.append(item.get('parte'))
                    items_carta_factura.append(data_item)
                    consecutivo += 1

        for item in detalle:
            total = 0
            #leyendas.append(item.get('leyenda'))
            if item.get('tipo') == 'I':
                if  CatalogoLeyenda.objects.filter(ItemPT=item.get('parte'), Operating_Unit=org_code, Customer_Number=customer_number, is_active=True).exists():
                    leyenda_catalogo = CatalogoLeyenda.objects.filter(ItemPT=item.get('parte'),
                                                                      Operating_Unit=org_code,
                                                                      Customer_Number=customer_number,
                                                                      is_active=True)
                    leyendas.append(leyenda_catalogo.get().Leyenda_Comercio)

            if bandera != 'F':
                if item.get('tipo') == 'E' and item.get('bandera') != 'F' and org_code == 'I22':
                    total = float(item.get('peso')) * item.get('cantidad')
                    total_neto_emp += total
                elif item.get('tipo') == 'E'  and item.get('bandera') != 'F':
                    total = float(item.get('peso')) * item.get('cantidad')
                    total_neto_emp += total

        # lista de items oracle
        #data_oracle = []
        # actualizar embarque
        embarque = EncabezadoEmbarque.objects.get(folio=folio)

        if embarque.factura is None and len(data_oracle_info.get('data', [])) > 0:
            embarque.factura = data_oracle_info.get('data', [])[0].get('FACTURA')
            embarque.save()

        # Recorrer todos los registros y sumar 'PESO_NETO'
        for registro in data_oracle_info.get('data', []):

            descripcion_list_oracle.append(registro['ITEM_DESCRIPTION'])

            # Asegurarse de que 'PESO_NETO' exista en el registro y sea un número
            if 'PESO_NETO' in registro:
                total_peso_neto += registro['PESO_NETO']
            if 'QUANTITY' in registro:
                cant_tot_piezas += registro['QUANTITY']

            peso_item = 0
            if bandera != 'F':
                for item in detalle:
                    peso_local = 0
                    if item.get('tipo') == 'E' and registro['ITEM'] == item.get('itemEmb') and item.get('bandera') != 'F':
                        peso_local = float(item.get('peso')) * item.get('cantidad')
                        # peso bruto total del item empaque
                        peso_item += peso_local
            elif org_code == 'I22':
                for item in detalle:
                    peso_local = 0
                    if item.get('tipo') == 'E' and registro['ITEM'] == item.get('itemEmb') and item.get('bandera') != 'F':
                        peso_local = float(item.get('peso')) * item.get('cantidad')
                        # peso bruto total del item empaque
                        peso_item += peso_local

            # obtener los pallets cantidad de bultos por item
            cant_pallet = 0
            for pallet in data_items_embarque.get('data', []):
                if pallet.get('parte') == registro['ITEM']:
                    cant_pallet +=1

            # peso bruto total parte(item) PT
            peso_bruto_item = registro['PESO_NETO'] + peso_item
            registro['PESO_BRUTO'] = peso_bruto_item
            registro['CANT_PALLET'] = cant_pallet
            # agregar items oracle
            data_oracle.append(registro)


    except requests.exceptions.RequestException as e:
        # Manejo de errores de red
        print(f"Error de red al realizar la solicitud: {e}")
    except KeyError:
        # Manejo de errores de clave
        print("Error: No se encontró el campo 'data' en la respuesta JSON")

    # Renderizar el template con los datos obtenidos
    if tipo == 1:
        html_content = render_to_string('bill_of_lading.html', {
            'encabezado': data_encabezado_embarque.get('data', [{}]),
            'itemsQR': data_items_embarque.get('data', []),
            'cantidad_pallets': len(data_items_embarque.get('data', [])),
            'detalle': data_detalle_embarque.get('data', [{}]),
            'transporte': data_transporte_embarque.get('data', [{}]),
            'oracle': data_oracle,
            'PESO_NETO': total_peso_neto,
            'Peso_Bruto': (total_peso_neto + total_neto_emp),
            'leyendas': leyendas
        })
    elif tipo==2:
        html_content = render_to_string('Packing_list.html', {
            'encabezado': data_encabezado_embarque.get('data', [{}]),
            'itemsQR': data_items_embarque.get('data', []),
            'cantidad_pallets': len(data_items_embarque.get('data', [])),
            'detalle': data_detalle_embarque.get('data', [{}]),
            'transporte': data_transporte_embarque.get('data', [{}]),
            'oracle': data_oracle,
        })
    elif tipo==3:
        html_content = render_to_string('carta_instrucciones.html', {
            'encabezado': data_encabezado_embarque.get('data', [{}]),
            'itemsQR': data_items_embarque.get('data', []),
            'cantidad_pallets': len(data_items_embarque.get('data', [])),
            'detalle': data_detalle_embarque.get('data', [{}]),
            'transporte': data_transporte_embarque.get('data', [{}]),
            'oracle': data_oracle,
            'PESO_NETO': total_peso_neto,
            'Peso_Bruto': (total_peso_neto + total_neto_emp),
            'piezasTot':cant_tot_piezas,
            'incortem_data': data_incoterm_cliente.get('data', {})[0] if len(data_incoterm_cliente.get('data', {})) > 0 else data_incoterm_cliente.get('data', {}),
            'data_prov': data_prov,
            'fraccion': fraccion,
            'descripciones_list_oracle': descripcion_list_oracle
        })
    elif tipo==4:
        html_content = render_to_string('Checklist.html', {
            'encabezado': data_encabezado_embarque.get('data', [{}]),
            'itemsQR': data_items_embarque.get('data', []),
            'cantidad_pallets': len(data_items_embarque.get('data', [])),
            'detalle': data_detalle_embarque.get('data', [{}]),
            'transporte': data_transporte_embarque.get('data', [{}]),
            'oracle': data_oracle,
            'Peso_Bruto': (total_peso_neto + total_neto_emp),
        })
    elif tipo==5:
        html_content = render_to_string('Carta_Factura.html', {
            'encabezado': data_encabezado_embarque.get('data', [{}]),
            'itemsQR': data_items_embarque.get('data', []),
            'cantidad_pallets': len(data_items_embarque.get('data', [])),
            'detalle': data_detalle_embarque.get('data', [{}]),
            'transporte': data_transporte_embarque.get('data', [{}]),
            'oracle': data_oracle,
            'items_carta_factura': items_carta_factura,
            'total': total_carta_factura
        })


    # Devolver la respuesta con el contenido HTML
    return HttpResponse(html_content)



def export_transportistas3(request):
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    warehouse = request.GET.get('wh')
    pedido = request.GET.get('pedido')
    factura = request.GET.get('factura')
    folio = request.GET.get('folio')

    filtros = Q()

    if fecha_inicio and fecha_fin:
        fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d')
        fecha_fin = fecha_fin.replace(hour=23, minute=59, second=59)

        fecha_inicio = timezone2.make_aware(fecha_inicio, timezone=timezone2.utc)
        fecha_fin = fecha_fin.replace(tzinfo=ZoneInfo('UTC'))

        filtros &= Q(fecha_creacion__range=(fecha_inicio, fecha_fin))

    if warehouse:
        filtros &= Q(warehouse=warehouse)
    if pedido:
        filtros &= Q(pedido=pedido)
    if factura:
        filtros &= Q(factura=factura)
    if folio:
        filtros &= Q(folio=folio)

    encabezados = EncabezadoEmbarque.objects.filter(filtros, is_active=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Embarques"

    # Título
    ws.merge_cells('A1:G1')
    title_cell = ws['A1']
    title_cell.value = "Reporte de Embarques"
    title_cell.font = Font(name='Tahoma', size=26, bold=True)
    title_cell.alignment = Alignment(horizontal="left")

    # Fecha de generación
    now = datetime.now()
    ws.merge_cells('H1:L1')
    fecha_generado_cell = ws['H1']
    fecha_generado_cell.value = "Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
    fecha_generado_cell.font = Font(name='Tahoma', size=12, bold=True)
    fecha_generado_cell.alignment = Alignment(horizontal="right", vertical="center")

    # Encabezados de columna
    headers = [
        "Folio Embarque", " Creación", "Factura", "No. Pedido", "No. Cliente", "Cliente", "Orden de Compra", "Ship To", "Bill To", "Nombre del usuario", "Exportación", "Folio Etiqueta",
        "Item", "Descripción Item", "Cantidad", "Fecha Etiqueta", "Sello", "País Origen", "Observaciones", "Fracción Arancelaria", "Numero Immex", "Tipo de Transporte", "SCAC", "Operador",
        "Línea Tranporte", "Tamaño Unidad", "No. Caja", "No. Contenedor", "Placas"
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col_num, value=header)
        cell.font = Font(name='Tahoma', size=12, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
        cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

    #url_api_pruebas = 'http://198.19.82.227:8080'
    url_api_pruebas = 'https://test-salidamaterial.questum.net:8070'
    # Agregar datos a partir de la fila 3
    row_num = 3

    for encabezado in encabezados:
        # Obtener datos de Oracle API
        data_oracle_info = {}
        try:
            url = f'{url_api_pruebas}/Embarques/get-oracle-data/?folio={encabezado.folio}'
            response = requests.get(url)
            response.raise_for_status()
            data_oracle_info = response.json()
        except (requests.RequestException, ValueError):
            data_oracle_info = {}

        # Obtener objetos de BD
        try:
            planta = Planta.objects.get(ClavePlanta=encabezado.planta, is_active=True)
        except Planta.DoesNotExist:
            planta = None

        detalles = ItemQR.objects.filter(folio=encabezado.folio, is_active=True)

        try:
            create_by = CustomUser1.objects.get(NoNomina=encabezado.create_by, is_active=True)
        except CustomUser1.DoesNotExist:
            create_by = None

        try:
            transporte = InformacionDocumentos.objects.get(embarque=encabezado.folio)
        except InformacionDocumentos.DoesNotExist:
            transporte = None

        for detalle in detalles:
            # Normaliza la estructura
            data_list = data_oracle_info if isinstance(data_oracle_info, list) else []

            # Buscar item
            dato = next(
                (
                    item for item in data_list
                    if isinstance(item, dict) and item.get("ITEM") == detalle.parte
                ),
                {}
            )
            # Asegura que sea un dict aunque no haya datos

            row_data = [
                encabezado.folio,
                encabezado.fecha_creacion.strftime('%Y-%m-%d %H:%M'),
                encabezado.factura,
                encabezado.pedido,
                encabezado.customer_number,
                encabezado.customer,
                encabezado.ordenC,
                dato.get("RAZON_SOCIAL_SHIP", ""),
                dato.get("RAZON_SOCIAL_BILL", ""),
                create_by.name if create_by else "",
                encabezado.exportacion,
                detalle.folio_qr,
                detalle.parte,
                dato.get("ITEM_DESCRIPTION", ""),
                detalle.cantidad,
                detalle.fecha if detalle.fecha else "",
                encabezado.sello or "",
                encabezado.pais or "",
                encabezado.observaciones or "",
                transporte.fraccion if transporte else "",
                transporte.pitex if transporte else "",
                transporte.tipo if transporte else "",
                transporte.scac if transporte else "",
                transporte.transportista if transporte else "",
                transporte.transporte if transporte else "",
                transporte.unidad if transporte else "",
                transporte.caja if transporte else "",
                transporte.trailer if transporte else "",
                transporte.placas if transporte else "",
            ]

            # Escribir en el Excel
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.font = Font(name='Tahoma', size=10)
                cell.fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")
                cell.border = Border(bottom=Side(style='thin', color="000000"))

            row_num += 1

    # Ajuste automático del ancho de columnas
    for column_cells in ws.columns:
        valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
        if valid_cells:
            max_length = max(len(str(cell.value)) for cell in valid_cells)
            adjusted_width = min(max_length + 5, 75)
            ws.column_dimensions[valid_cells[0].column_letter].width = adjusted_width

            # Activar ajuste de texto en cada celda válida
            for cell in valid_cells:
                if cell.row > 2:  # Solo aplicar wrap_text si está después de la fila 2
                    cell.alignment = Alignment(wrap_text=True)

    fecha_actual = datetime.now().strftime('%Y%m%d_%H%M%S')
    # Exportar el archivo Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=Reporte_Embarques_{fecha_actual}.xlsx'
    wb.save(response)
    return response


def export_transportistas(request):
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    warehouse = request.GET.get('wh')
    pedido = request.GET.get('pedido')
    factura = request.GET.get('factura')
    folio = request.GET.get('folio')

    filtros = Q()

    if fecha_inicio and fecha_fin:
        fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d')
        fecha_fin = fecha_fin.replace(hour=23, minute=59, second=59)

        fecha_inicio = timezone2.make_aware(fecha_inicio, timezone=timezone2.utc)
        fecha_fin = fecha_fin.replace(tzinfo=ZoneInfo('UTC'))

        filtros &= Q(fecha_creacion__range=(fecha_inicio, fecha_fin))

    if warehouse:
        filtros &= Q(warehouse=warehouse)
    if pedido:
        filtros &= Q(pedido=pedido)
    if factura:
        filtros &= Q(factura=factura)
    if folio:
        filtros &= Q(folio=folio)

    encabezados = EncabezadoEmbarque.objects.filter(filtros, is_active=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Embarques"

    # Título
    ws.merge_cells('A1:G1')
    title_cell = ws['A1']
    title_cell.value = "Reporte de Embarques"
    title_cell.font = Font(name='Tahoma', size=26, bold=True)
    title_cell.alignment = Alignment(horizontal="left")

    # Fecha de generación
    now = datetime.now()
    ws.merge_cells('H1:O1')
    fecha_generado_cell = ws['H1']
    fecha_generado_cell.font = Font(name='Tahoma', size=12, bold=True)
    fecha_generado_cell.value = "Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
    fecha_generado_cell.alignment = Alignment(horizontal="right", vertical="center")

    # Encabezados de columna
    headers = [
        "Folio", "Factura", "Fecha", "Planta", "Nombre del usuario", "No. Pedido","No. Cliente", "Cliente",
        "Item (PT, Empaque y Servicio)", "Descripción", "Cantidad", "Unidad", "Precio", "Locator", "Subinventario"
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col_num, value=header)
        cell.font = Font(name='Tahoma', bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
        cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

    # Agregar datos a partir de la fila 2
    row_num = 3
    for encabezado in encabezados:
        planta = Planta.objects.get(ClavePlanta=encabezado.planta)
        detalles = DetalleEmbarque.objects.filter(folio=encabezado.folio, is_active=True)
        create_by = CustomUser1.objects.get(NoNomina=encabezado.create_by, is_active=True)
        for detalle in detalles:
            row_data = [
                encabezado.folio,
                encabezado.factura,
                encabezado.fecha_creacion.strftime('%Y-%m-%d %H:%M'),
                planta.Planta,
                create_by.name,
                encabezado.pedido,
                encabezado.customer_number,
                encabezado.customer,
                detalle.parte,
                detalle.descripcion,
                detalle.cantidad,
                detalle.um,
                float(detalle.precio) if detalle.precio else None,
                detalle.locator,
                detalle.subinventary,
            ]

            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.font = Font(name='Tahoma', size=10)
                cell.fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")
                cell.border = Border(bottom=Side(style='thin', color="000000"))
            row_num += 1

    # Ajuste automático del ancho de columnas
    for column_cells in ws.columns:
        valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
        if valid_cells:
            max_length = max(len(str(cell.value)) for cell in valid_cells)
            adjusted_width = min(max_length + 5, 75)
            ws.column_dimensions[valid_cells[0].column_letter].width = adjusted_width

            # Activar ajuste de texto en cada celda válida
            for cell in valid_cells:
                if cell.row > 2:  # Solo aplicar wrap_text si está después de la fila 2
                    cell.alignment = Alignment(wrap_text=True)

    fecha_actual = datetime.now().strftime('%Y%m%d_%H%M%S')
    # Exportar el archivo Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=Reporte_Embarques_{fecha_actual}.xlsx'
    wb.save(response)
    return response


def export_transportistas2(request):
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    warehouse = request.GET.get('wh')
    pedido = request.GET.get('pedido')
    factura = request.GET.get('factura')
    folio = request.GET.get('folio')

    filtros = Q()

    if fecha_inicio and fecha_fin:
        fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d')
        fecha_fin = fecha_fin.replace(hour=23, minute=59, second=59)

        fecha_inicio = timezone2.make_aware(fecha_inicio, timezone=timezone2.utc)
        fecha_fin = fecha_fin.replace(tzinfo=ZoneInfo('UTC'))

        filtros &= Q(fecha_creacion__range=(fecha_inicio, fecha_fin))

    if warehouse:
        filtros &= Q(warehouse=warehouse)
    if pedido:
        filtros &= Q(pedido=pedido)
    if factura:
        filtros &= Q(factura=factura)
    if folio:
        filtros &= Q(folio=folio)

    encabezados = EncabezadoEmbarque.objects.filter(filtros, is_active=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Embarques"

    # Título
    ws.merge_cells('A1:G1')
    title_cell = ws['A1']
    title_cell.value = "Reporte de Embarques"
    title_cell.font = Font(name='Tahoma', size=26, bold=True)
    title_cell.alignment = Alignment(horizontal="left")

    # Fecha de generación
    now = datetime.now()
    ws.merge_cells('H1:L1')
    fecha_generado_cell = ws['H1']
    fecha_generado_cell.value = "Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
    fecha_generado_cell.font = Font(name='Tahoma', size=12, bold=True)
    fecha_generado_cell.alignment = Alignment(horizontal="right", vertical="center")

    # Encabezados de columna
    headers = [
        "Folio", "Factura", "Fecha", "Planta", "Nombre del usuario", "No. Pedido", "No. Cliente", "Cliente", "Folio Pallet",
        "Item (PT, Empaque y Servicio)", "Cantidad", "Fecha Pallet"
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col_num, value=header)
        cell.font = Font(name='Tahoma', size=12, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
        cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

    # Agregar datos a partir de la fila 3
    row_num = 3
    for encabezado in encabezados:
        planta = Planta.objects.get(ClavePlanta=encabezado.planta, is_active=True)
        detalles = ItemQR.objects.filter(folio=encabezado.folio, is_active=True)
        create_by = CustomUser1.objects.get(NoNomina=encabezado.create_by, is_active=True)

        for detalle in detalles:
            row_data = [
                encabezado.folio,
                encabezado.factura,
                encabezado.fecha_creacion.strftime('%Y-%m-%d %H:%M'),
                planta.Planta,
                create_by.name,
                encabezado.pedido,
                encabezado.customer_number,
                encabezado.customer,
                detalle.folio_qr,
                detalle.parte,
                detalle.cantidad,
                detalle.fecha,
            ]

            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.font = Font(name='Tahoma', size=10)
                cell.fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")
                cell.border = Border(bottom=Side(style='thin', color="000000"))
            row_num += 1

    # Ajuste automático del ancho de columnas
    for column_cells in ws.columns:
        valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
        if valid_cells:
            max_length = max(len(str(cell.value)) for cell in valid_cells)
            adjusted_width = min(max_length + 5, 75)
            ws.column_dimensions[valid_cells[0].column_letter].width = adjusted_width

            # Activar ajuste de texto en cada celda válida
            for cell in valid_cells:
                if cell.row > 2:  # Solo aplicar wrap_text si está después de la fila 2
                    cell.alignment = Alignment(wrap_text=True)

    fecha_actual = datetime.now().strftime('%Y%m%d_%H%M%S')
    # Exportar el archivo Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=Reporte_Embarques_{fecha_actual}.xlsx'
    wb.save(response)
    return response

from utils.service import SFTPFacturasService


class SFTPListarArchivosPorFolioAPIView(APIView):
    """
    GET /api/sftp/facturas/?folio=FDM_20250326_0017
    """

    def get(self, request):
        service = SFTPFacturasService()
        try:
            folio = request.query_params.get("folio")

            if not folio:
                return Response({
                    "success": False,
                    "message": "El parámetro 'folio' es requerido",
                    "data": None
                }, status=status.HTTP_400_BAD_REQUEST)

            archivos = service.list_files(folio)

            return Response({
                "success": True,
                "message": "Archivos obtenidos correctamente",
                "data": {
                    "folio": folio,
                    "total": len(archivos),
                    "archivos": archivos
                }
            }, status=status.HTTP_200_OK)

        except FileNotFoundError:
            return Response({
                "success": False,
                "message": f"No existe la carpeta para el folio '{request.query_params.get('folio')}'",
                "data": None
            }, status=status.HTTP_404_NOT_FOUND)

        except ValueError as e:
            return Response({
                "success": False,
                "message": str(e),
                "data": None
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al listar archivos del SFTP: {str(e)}",
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        finally:
            service.close()

import io
import zipfile
from utils.service import SFTPFacturasService

class SFTPDescargarArchivoAPIView(APIView):

    def get(self, request):
        service = SFTPFacturasService()

        try:
            folio = request.query_params.get("folio")

            if not folio:
                return Response({
                    "success": False,
                    "message": "folio es requerido",
                    "data": None
                }, status=400)

            archivos = service.list_files(folio)

            if not archivos:
                return Response({
                    "success": False,
                    "message": "No hay archivos para este folio",
                    "data": None
                }, status=404)

            zip_buffer = io.BytesIO()

            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for archivo in archivos:
                    try:
                        ruta = archivo["ruta"].replace("\n", "").strip()  # 👈 limpieza
                        nombre_archivo = archivo["nombre"]

                        file_obj = service.open_file(folio, nombre_archivo)
                        contenido = file_obj.read()
                        file_obj.close()

                        print(nombre_archivo, "SIZE:", len(contenido))  # debug

                        zip_file.writestr(nombre_archivo, contenido)

                    except Exception as e:
                        print(f"Error con archivo {archivo}: {e}")
            service.close()

            zip_buffer.seek(0)

            response = HttpResponse(
                zip_buffer,
                content_type='application/zip'
            )

            response['Content-Disposition'] = f'attachment; filename="{folio}.zip"'

            return response

        except Exception as e:
            service.close()
            return Response({
                "success": False,
                "message": str(e),
                "data": None
            }, status=500)


# consulta de Item Std pack vista
def item_std_query(request):
    item = request.GET.get('item')
    warehouse = request.GET.get('warehouse')

    if not item:
        return JsonResponse({'status': 'error', 'message': 'El parámetro item es obligatorio'}, status=400)

    if not warehouse:
        return JsonResponse({'status': 'error', 'message': 'El parámetro warehouse es obligatorio'}, status=400)

    dsn = cx_Oracle.makedsn(
        DATABASE_CONFIG['host'],
        DATABASE_CONFIG['port'],
        sid=DATABASE_CONFIG['sid']
    )

    connection = None

    try:
        connection = cx_Oracle.connect(
            user=DATABASE_CONFIG['username'],
            password=DATABASE_CONFIG['password'],
            dsn=dsn
        )

        cursor = connection.cursor()

        query = """
            SELECT *
            FROM APPS.XXGQ_INV_EMB_AVAILABILITY
            WHERE item = :item
              AND warehouse = :warehouse
        """

        cursor.execute(query, [item, warehouse])

        row = cursor.fetchone()

        if not row:
            return JsonResponse({
                'status': 404,
                'message': f'No se encontró información para el item {item} en el warehouse {warehouse}.'
            })

        columns = [col[0] for col in cursor.description]
        data = dict(zip(columns, row))

        return JsonResponse({
            'status': 200,
            'message': 'success',
            'data': data
        })

    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'status': 'error', 'message': error.message}, status=500)

    finally:
        if connection:
            connection.close()

# filtrar items de empaque
def get_items_emp_std(request):
    warehouse = request.GET.get('warehouse')
    q = request.GET.get('q')

    if not warehouse:
        return JsonResponse({'estatus': 'error', 'message': 'warehouse obligatorio'}, status=400)

    dsn = cx_Oracle.makedsn(
        DATABASE_CONFIG['host'],
        DATABASE_CONFIG['port'],
        sid=DATABASE_CONFIG['sid']
    )

    connection = cx_Oracle.connect(
        user=DATABASE_CONFIG['username'],
        password=DATABASE_CONFIG['password'],
        dsn=dsn
    )

    try:
        cursor = connection.cursor()

        # LISTA
        if not q:
            query = """
                SELECT *
                FROM (
                    SELECT
                        WAREHOUSE, CATEGORIA, ITEM, ITEM_DESCRIPTION,
                        ON_HAND, AVAILABILITY, LOCATOR, COSTO, PRECIO,
                        LARGO, ANCHO, ALTURA, PESO,
                        UNIDAD_PESO, UNIDAD_DIMENSIONES,
                        STATUS_FLAG, STATUS_DESCRIPTION,
                        ORDER_NUMBER, NAME,
                        ROW_NUMBER() OVER (
                            PARTITION BY WAREHOUSE, ITEM
                            ORDER BY ORDER_NUMBER DESC
                        ) rn
                    FROM APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS
                    WHERE CATEGORIA = 'ENVASES Y EMPAQUES'
                      AND WAREHOUSE = :warehouse
                )
                WHERE rn = 1
                FETCH FIRST 50 ROWS ONLY
            """

            cursor.execute(query, {"warehouse": warehouse})

        # SEARCH
        else:
            query = """
                SELECT *
                FROM (
                    SELECT
                        WAREHOUSE, CATEGORIA, ITEM, ITEM_DESCRIPTION,
                        ON_HAND, AVAILABILITY, LOCATOR, COSTO, PRECIO,
                        LARGO, ANCHO, ALTURA, PESO,
                        UNIDAD_PESO, UNIDAD_DIMENSIONES,
                        STATUS_FLAG, STATUS_DESCRIPTION,
                        ORDER_NUMBER, NAME,
                        ROW_NUMBER() OVER (
                            PARTITION BY WAREHOUSE, ITEM
                            ORDER BY ORDER_NUMBER DESC
                        ) rn
                    FROM APPS.XXGQ_INV_EMB_EMPAQUES_SERVICIOS
                    WHERE CATEGORIA = 'ENVASES Y EMPAQUES'
                      AND WAREHOUSE = :warehouse
                      AND (
                          UPPER(ITEM) LIKE UPPER(:q)
                          OR UPPER(ITEM_DESCRIPTION) LIKE UPPER(:q)
                      )
                )
                WHERE rn = 1
            """

            cursor.execute(query, {
                "warehouse": warehouse,
                "q": f"%{q}%"
            })

        result = cursor.fetchall()
        columns = [col[0] for col in cursor.description]
        data = [dict(zip(columns, row)) for row in result]
        # Retornar los datos en formato JSON
        return JsonResponse({'message': 'success', 'data': data,'status': 200 }, safe=False)
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        return JsonResponse({'estatus': 'error', 'message': error.message})
    finally:
        # Cerrar la conexión
        if connection:
            connection.close()

class ItemQRValidate(APIView):

    def post(self, request):
        try:
            folio_qr = request.data.get('folio_qr')
            parte = request.data.get('parte')
            wh = request.data.get('wh')

            # Validaciones
            if not folio_qr:
                return Responses.error(
                    data={"msg": "folio_qr es requerido"},
                    status=400
                )

            if not parte:
                return Responses.error(
                    data={"msg": "parte es requerido"},
                    status=400
                )

            if not wh:
                return Responses.error(
                    data={"msg": "wh es requerido"},
                    status=400
                )

            # Subquery para estatus del encabezado
            encabezado_sub = EncabezadoEmbarque.objects.filter(
                folio=OuterRef('folio')
            ).values('estatus_id')[:1]

            print("INPUT:", folio_qr, parte, wh)

            query = ItemQR.objects.annotate(
                estatus_id_encabezado=Subquery(encabezado_sub)
            ).filter(
                folio_qr=folio_qr,
                parte=parte,
                is_active=True,
                folio__in=EncabezadoEmbarque.objects.filter(warehouse=wh).values('folio')
            ).exclude(
                estatus_id_encabezado=5
            )

            print("SQL:", query.query)
            print("COUNT:", query.count())

            for item in query.values('folio', 'folio_qr', 'parte', 'is_active', 'estatus_id_encabezado'):
                print(item)
            # Validación
            existe = ItemQR.objects.annotate(
                estatus_id_encabezado=Subquery(encabezado_sub)
            ).filter(
                folio_qr=folio_qr,
                parte=parte,
                is_active=True,
                folio__in=EncabezadoEmbarque.objects.filter(warehouse=wh).values('folio')
            ).exclude(
                estatus_id_encabezado=5  # Cancelado
            ).exists()

            if existe:
                return Responses.success(
                    data={
                        "valid": False,
                        "msg": "QR ya escaneado en un embarque activo en esta Planta"
                    }
                )

            return Responses.success(
                data={
                    "valid": True,
                    "msg": "QR válido para escaneo"
                }
            )

        except Exception as e:
            return Responses.error(
                data={"msg": str(e)},
                status=500
            )
            