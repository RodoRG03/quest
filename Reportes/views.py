import datetime
import os
from zoneinfo import ZoneInfo
import qrcode
from io import BytesIO
from pytz import timezone
import requests
import openpyxl
from django.core.files.base import ContentFile
from django.utils.dateparse import parse_date
from openpyxl.cell import MergedCell
from openpyxl.styles import Font, Alignment, PatternFill
from pytz import timezone
from django.utils import timezone as timezone2
from openpyxl.styles import Border, Side
from OrdenEntrada.models import Transportista, EstatusOE, AdjuntosFactura, AdjuntosRemision, AdjuntosPaqueteria, \
    AdjuntosRetornoMaterial, Paqueteria
from django.http import HttpResponse
from django.template.loader import render_to_string
from datetime import datetime
<<<<<<< HEAD

=======
>>>>>>> embCamb
from OSQuestum import settings
from OrdenSalida.models import AdjuntosOrdenes

def export_transportistas(request):
    # Obtener los parámetros de filtro de la solicitud
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    planta_id = request.GET.get('planta')
    persona_recibe = request.GET.get('persona_recibe')
    factura = request.GET.get('factura')
    Remision = request.GET.get('Remision')
    Paqueteria_id = request.GET.get('Paqueteria')
    Retorno = request.GET.get('Retorno')

    if factura == 'true' :
        factura = True
    elif factura == 'false':
        factura = False

    if Remision == 'true' :
        Remision = True
    elif Remision == 'false':
        Remision = False

    if Retorno == 'true' :
        Retorno = True
    elif Retorno == 'false':
        Retorno = False

    # Filtrar los transportistas según los parámetros
    transportistas = Transportista.objects.all()

    if fecha_inicio and fecha_fin:
        fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d')

        fecha_fin = fecha_fin.replace(hour=23, minute=59, second=59)

        fecha_inicio = timezone2.make_aware(fecha_inicio, timezone=timezone2.utc)
        fecha_fin = fecha_fin.replace(tzinfo=ZoneInfo('UTC'))
        # # Convertir fechas de cadena a objetos de fecha
        # fecha_inicio = parse_date(fecha_inicio)
        # fecha_fin = parse_date(fecha_fin)

        transportistas = transportistas.filter(fecha_creacion__range=(fecha_inicio, fecha_fin))

    if planta_id:
        transportistas = transportistas.filter(planta_id=planta_id)

    if persona_recibe:
        transportistas = transportistas.filter(persona_recibe__icontains=persona_recibe)

    # Usar select_related para optimizar las consultas de claves foráneas
    transportistas = transportistas.select_related('proveedor', 'planta')

    if factura == True:
        factura_l = AdjuntosFactura.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.filter(folio__in=factura_l)
        list_f = transportistas.values_list('folio', flat=True)
    elif factura == False:
        factura_l = AdjuntosFactura.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.exclude(folio__in=factura_l)
        list_f = transportistas.values_list('folio', flat=True)


    if Paqueteria_id is not None:
        transportistas = transportistas.filter(paqueteria=int(Paqueteria_id))


    if Remision == True:
        Remision_list = AdjuntosRemision.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.filter(folio__in=Remision_list)
        list_rm = transportistas.values_list('folio', flat=True)
    elif Remision == False:
        Remision_list = AdjuntosRemision.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.exclude(folio__in=Remision_list)
        list_rm = transportistas.values_list('folio', flat=True)



    if Retorno==True:
        Retorno_list = AdjuntosRetornoMaterial.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.filter(folio__in=Retorno_list)
        list_r = transportistas.values_list('folio', flat=True)
    elif Retorno == False:
        Retorno_list = AdjuntosRetornoMaterial.objects.all().values_list('Folio', flat=True)
        transportistas = transportistas.exclude(folio__in=Retorno_list)
        list_r = transportistas.values_list('folio', flat=True)

    # Crear una lista de listas con los datos que quieres exportar
    data = [
        ["Folio", "Estatus de la Orden", "Nombre Transportista", "Placas de Transporte",
         "Proveedor", "Tipo de Entrega", "Persona Recibe", "Planta",
         "Fecha de Creación", "Paqueteria"]
    ]
    for t in transportistas:
        proveedor = t.proveedor.razon_social if t.proveedor else ""
        planta = t.planta.Planta if t.planta else ""
        estatus_nom = EstatusOE.objects.get(id=t.estatus).nombre
        mexico_tz = timezone('America/Mexico_City')
        fecha_creacion = t.fecha_creacion.astimezone(mexico_tz)

        if t.paqueteria is None :
            Nombre_Paqueteria = None
        else:
            Nombre_Paqueteria = Paqueteria.objects.get(id=t.paqueteria).Clave

        data.append([
            t.folio, estatus_nom, t.nombre, t.placas_transporte,
            proveedor, t.get_tipo_entrega_display(), t.persona_recibe,
            planta, fecha_creacion.strftime('%Y-%m-%d %I:%M:%S %p') if fecha_creacion else "",
            Nombre_Paqueteria if Nombre_Paqueteria else "Sin Paqueteria"

        ])

    # Crear el archivo Excel usando openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Transportistas"

    # Añadir el título a la primera hoja
    ws.merge_cells('A1:C1')
    title_cell = ws['A1']
    title_cell.value = "Reporte Ordenes de Entrada"
    title_cell.font = Font(size=26, bold=True)
    title_cell.alignment = Alignment(horizontal="left")

    now = datetime.now()
    Fecha_Generado = ws['J1']
    Fecha_Generado.value = "Fecha Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
    Fecha_Generado.alignment = Alignment(horizontal="left")

    # Insertar la imagen del logo
    # logo_path = "Reportes/static/QUES_Firma_fondo_blanco_rgb-01.png"
    # img = Image(logo_path)
    # img.width, img.height = 200, 100
    # ws.add_image(img, 'J2')

    # Añadir el encabezado en la fila 6
    for col_num, header in enumerate(data[0], 1):
        cell = ws.cell(row=7, column=col_num, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
        cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

    # Añadir los datos de transportistas
    for row_num, row_data in enumerate(data[1:], 8):
        for col_num, cell_value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col_num, value=cell_value)
            cell.fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")
            cell.border = Border(bottom=Side(style='thin', color="000000"))

    # Ajustar el ancho de las columnas automáticamente
    for column_cells in ws.columns:
        valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
        if valid_cells:
            length = max(len(str(cell.value)) for cell in valid_cells)
            ws.column_dimensions[valid_cells[0].column_letter].width = length


    if factura == True:
        ws_facturas = wb.create_sheet(title="Facturas")

        # Añadir encabezado para la hoja de Facturas
        ws_facturas.merge_cells('A1:D1')
        title_cell = ws_facturas['A1']
        title_cell.value = "Reporte de Facturas"
        title_cell.font = Font(size=26, bold=True)
        title_cell.alignment = Alignment(horizontal="left")

        ws_facturas['J1'].value = "Fecha Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
        # ws_facturas.add_image(img, 'J2')

        # Encabezados para la hoja de Facturas
        headers = ["Folio", "Factura",]
        for col_num, header in enumerate(headers, 1):
            cell = ws_facturas.cell(row=7, column=col_num, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

        # Obtener los datos de facturas y añadirlos a la hoja
        facturas = AdjuntosFactura.objects.filter(Folio__in=list_f)
        for row_num, factura in enumerate(facturas, 8):
            ws_facturas.cell(row=row_num, column=1, value=factura.Folio)
            ws_facturas.cell(row=row_num, column=2, value=factura.Factura)

        # Ajustar el ancho de las columnas automáticamente para la hoja de Facturas
        for column_cells in ws_facturas.columns:
            valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
            if valid_cells:
                length = max(len(str(cell.value)) for cell in valid_cells)
                ws_facturas.column_dimensions[valid_cells[0].column_letter].width = length



    if Remision == True:
        ws_Remision = wb.create_sheet(title="Remision")

        # Añadir encabezado para la hoja de Facturas
        ws_Remision.merge_cells('A1:D1')
        title_cell = ws_Remision['A1']
        title_cell.value = "Reporte de Remision"
        title_cell.font = Font(size=26, bold=True)
        title_cell.alignment = Alignment(horizontal="left")

        ws_Remision['J1'].value = "Fecha Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
        # ws_Remision.add_image(img, 'J2')

        # Encabezados para la hoja de Remision
        headers = ["Folio", "Remision", "Orden_Compra"]
        for col_num, header in enumerate(headers, 1):
            cell = ws_Remision.cell(row=7, column=col_num, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

        # Obtener los datos de Remision y añadirlos a la hoja
        Remision = AdjuntosRemision.objects.filter(Folio__in=list_rm)
        for row_num, factura in enumerate(Remision, 8):
            ws_Remision.cell(row=row_num, column=1, value=factura.Folio)
            ws_Remision.cell(row=row_num, column=2, value=factura.Remision)
            ws_Remision.cell(row=row_num, column=3, value=factura.Orden_Compra)

        # Ajustar el ancho de las columnas automáticamente para la hoja de Remision
        for column_cells in ws_Remision.columns:
            valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
            if valid_cells:
                length = max(len(str(cell.value)) for cell in valid_cells)
                ws_Remision.column_dimensions[valid_cells[0].column_letter].width = length

    if Retorno:
        ws_Retorno = wb.create_sheet(title="Retorno")

        # Añadir encabezado para la hoja de Facturas
        ws_Retorno.merge_cells('A1:E1')
        title_cell = ws_Retorno['A1']
        title_cell.value = "Reporte de Retorno"
        title_cell.font = Font(size=26, bold=True)
        title_cell.alignment = Alignment(horizontal="left")

        ws_Retorno['J1'].value = "Fecha Generado: " + now.strftime('%Y-%m-%d %I:%M:%S %p')
        # ws_Retorno.add_image(img, 'J2')

        # Encabezados para la hoja de Retorno
        headers = ["Folio", "Pedimento"]
        for col_num, header in enumerate(headers, 1):
            cell = ws_Retorno.cell(row=7, column=col_num, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.fill = PatternFill(start_color="D50032", end_color="D50032", fill_type="solid")

        # Obtener los datos de Retorno y añadirlos a la hoja
        Retorno = AdjuntosRetornoMaterial.objects.filter(Folio__in=list_r)
        for row_num, factura in enumerate(Retorno, 8):
            ws_Retorno.cell(row=row_num, column=1, value=factura.Folio)
            ws_Retorno.cell(row=row_num, column=2, value=factura.Orden_Salida)

        # Ajustar el ancho de las columnas automáticamente para la hoja de Retorno
        for column_cells in ws_Retorno.columns:
            valid_cells = [cell for cell in column_cells if not isinstance(cell, MergedCell) and cell.value]
            if valid_cells:
                length = max(len(str(cell.value)) for cell in valid_cells)
                ws_Retorno.column_dimensions[valid_cells[0].column_letter].width = length


    # Crear la respuesta HTTP con el archivo Excel
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="reporte_transportistas.xlsx"'

    # Guardar el archivo Excel en la respuesta
    wb.save(response)

    return response



def generar_reporte(request, folio):
    data_info_orden = {'data': {}}
    data_detalle_orden = {'data': []}
    data_Historial_FlujoAp = {'data': []}
    data_embarque_detalle = {'data': {}}
    data_ubicacion = {'data': {}}
    codigo_qr = None

    try:
        # Obtener información de la primera API
        url_info_orden = f'https://198.19.82.227/OrdenSalida/AddOrdenes/{folio}/'
        response_info_orden = requests.get(url_info_orden)
        data_info_orden = response_info_orden.json()

        id_cliente_proveedor = data_info_orden['data'][0]['cliente_proveedor']

        # Obtener detalle de la orden desde la segunda API
        url_detalle_orden = f'https://198.19.82.227/OrdenSalida/DetalleOrden/{folio}/'
        response_detalle_orden = requests.get(url_detalle_orden)
        data_detalle_orden = response_detalle_orden.json()

        # Obtener historial de flujo de aprobación
        url_Historial_FlujoAp = f'https://198.19.82.227/OrdenSalida/historial-orden/?folio={folio}'
        response_Historial_FlujoAp = requests.get(url_Historial_FlujoAp)
        data_Historial_FlujoAp = response_Historial_FlujoAp.json()

        # Obtener detalle de embarque
        url_embarque_detalle = f'https://198.19.82.227/Embarques/EmbarqueDetalle/{folio}/'
        response_embarque_detalle = requests.get(url_embarque_detalle)
        data_embarque_detalle = response_embarque_detalle.json()

        # Obtener ubicación de proveedor
        url_ubicacion = f'https://198.19.82.227/OrdenSalida/proveedores/{id_cliente_proveedor}/'
        response_ubicacion = requests.get(url_ubicacion)
        data_ubicacion = response_ubicacion.json()

       
        # Obtener codigo qr
        project_base_directory = settings.BASE_DIR
        archivo_codigo_qr = 'OrdenesFiles', folio, 'Codigo_qr', folio+'.png'
        #codigo_qr = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Codigo_qr', folio + '.png')
        
        if AdjuntosOrdenes.objects.filter(archivo_codigo_qr=archivo_codigo_qr).exists():
            # Obtener codigo qr
            #codigo_qr = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Codigo_qr', folio+'.png')
            codigo_qr = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Codigo_qr', folio+'_qr.png')
        else:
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
            codigo_qr = os.path.join(project_base_directory, 'OrdenesFiles', folio, 'Codigo_qr', folio+'_qr.png')


    except requests.exceptions.RequestException as e:
        # Manejo de errores de red
        print(f"Error de red al realizar la solicitud: {e}")
    except KeyError:
        # Manejo de errores de clave
        print("Error: No se encontró el campo 'data' en la respuesta JSON")

    # Filtrar los datos para obtener los detalles con 'Retorno = A' y 'Retorno = R'
    detalles_a = [d for d in data_detalle_orden.get('data', []) if d.get('Retorno') == 'A']
    detalles_r = [d for d in data_detalle_orden.get('data', []) if d.get('Retorno') == 'R']

    # Renderizar el template con los datos obtenidos
    html_content = render_to_string('Reporte_Orden.html', {
        'orden': data_info_orden.get('data', [{}])[0],
        'detalles_a': detalles_a,
        'detalles_r': detalles_r,
        'Historial_FlujoAp': data_Historial_FlujoAp.get('data', []),
        'embarque_detalle': data_embarque_detalle.get('data', {}),
        'ubicacion': data_ubicacion.get('data', {}),
        'codigo_qr': codigo_qr
    })

    # Devolver la respuesta con el contenido HTML
    return HttpResponse(html_content)
