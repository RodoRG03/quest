from django.urls import path
from .views import TransportLineList, TransportLineDetail, HorarioPlantaList, \
    HorarioPlantaDetail, DocumentacionList, DocumentacionDetail, AdjuntosFacturaList, AdjuntosFacturaDetail, \
    OrdenEntradaFacturaView, AdjuntosRemisionList, AdjuntosRemisionDetail, OrdenEntradaRemisionView, \
    AdjuntosAdjuntosPaqueteriaList, AdjuntosAdjuntosPaqueteriaDetail, OrdenEntradaAdjuntosPaqueteriaView, \
    AdjuntosAdjuntosRetornoMaterialList, AdjuntosAdjuntosRetornoMaterialDetail, OrdenEntradaAdjuntosRetornoMaterialView, \
    PaqueteriaList, PaqueteriaDetail, TransportistaList, TransportistaDetail, \
    OrdenEntradaList, OrdenEntradaDetail, TipoArchivoOrdenesList, TipoArchivoOrdenesDetail, BuscarFoliosEstatus, \
    ArchivoOrdenList, FileView, ArchivoOrdenDetail, HorariosByPlanta, TransportistaCancelar, FiltrosOrdenes, \
    ActualizarEstatusTransportista, PersonaRecibeList, PersonaRecibeDetail, get_po_lines, validate_po_order

urlpatterns = [
    path('linea-transporte/', TransportLineList.as_view(), name='transporte-list'),
    path('linea-transporte/<int:pk>/', TransportLineDetail.as_view(), name='transporte-detail'),
    path('horario/', HorarioPlantaList.as_view(), name='horario-list'),
    path('horario/<int:pk>/', HorarioPlantaDetail.as_view(), name='horario-detail'),
    path('transporte/', TransportistaList.as_view(), name='transporte-list'),
    path('transporte/<int:pk>/', TransportistaDetail.as_view(), name='transporte-detail'),
    path('ordenes/', OrdenEntradaList.as_view(), name='ordenes-list'),
    path('ordenes/<int:pk>/', OrdenEntradaDetail.as_view(), name='ordenes-detail'),
    path('tipos_archivo/', TipoArchivoOrdenesList.as_view(), name='tipos-archivos-list'),
    path('tipos_archivo/<int:pk>/', TipoArchivoOrdenesDetail.as_view(), name='tipos-archivos-detail'),
    path('archivo/', ArchivoOrdenList.as_view(), name='archivos-list'),
    path('archivo/<int:pk>/', ArchivoOrdenDetail.as_view(), name='archivos-detail'),
    path('api/file/', FileView.as_view(), name='file-view'),
    path('horario-planta/', HorariosByPlanta.as_view(), name='hoario'),
    path('cancelar-orden/', TransportistaCancelar.as_view(), name='cencelar-orden'),
    path('ordenes-por-plantas/<str:NoNomina>/', FiltrosOrdenes.as_view(), name='ordenes_por_plantas'),
    path('persona-recibe/', PersonaRecibeList.as_view(), name='persona-recibe'),
    path('persona-recibe/<int:pk>/', PersonaRecibeDetail.as_view(), name='persona-recibe'),

    #URL'S DE DANIEL VILLARREAL GONZLAEZ

    path('documentaciones/', DocumentacionList.as_view(), name='documentacion-list'),
    path('documentaciones/<int:pk>/', DocumentacionDetail.as_view(), name='documentacion-detail'),

    # Apis para la documentacion de facturas
    path('adjuntos-factura/', AdjuntosFacturaList.as_view(), name='adjuntosfactura-list'),
    path('adjuntos-factura/<int:pk>/', AdjuntosFacturaDetail.as_view(), name='adjuntosfactura-detail'),
    path('adjuntos-factura/<str:folio>/', OrdenEntradaFacturaView.as_view(), name='adjuntosfactura-folio'),

    # Apis para la documentacion de Remision
    path('adjuntos-remision/', AdjuntosRemisionList.as_view(), name='adjuntosfactura-list'),
    path('adjuntos-remision/<int:pk>/', AdjuntosRemisionDetail.as_view(), name='adjuntosfactura-detail'),
    path('adjuntos-remision/<str:folio>/', OrdenEntradaRemisionView.as_view(), name='adjuntosfactura-folio'),

    # Apis para la documentacion de Paqueteria
    path('adjuntos-paqueteria/', AdjuntosAdjuntosPaqueteriaList.as_view(), name='adjuntosfactura-list'),
    path('adjuntos-paqueteria/<int:pk>/', AdjuntosAdjuntosPaqueteriaDetail.as_view(), name='adjuntosfactura-detail'),
    path('adjuntos-paqueteria/<str:folio>/', OrdenEntradaAdjuntosPaqueteriaView.as_view(),name='adjuntosfactura-folio'),

    # Apis para la documentacion de RetornoMaterial
    path('adjuntos-retorno/', AdjuntosAdjuntosRetornoMaterialList.as_view(), name='adjuntosfactura-list'),
    path('adjuntos-retorno/<int:pk>/', AdjuntosAdjuntosRetornoMaterialDetail.as_view(), name='adjuntosfactura-detail'),
    path('adjuntos-retorno/<str:folio>/', OrdenEntradaAdjuntosRetornoMaterialView.as_view(),name='adjuntosfactura-folio'),

    # Apis para la documentacion de RetornoMaterial
    path('paqueteria/', PaqueteriaList.as_view(), name='paqueteria-list'),
    path('paqueteria/<int:pk>/', PaqueteriaDetail.as_view(), name='paqueteria-detail'),

    # Apis busqueda solo folios con rerorno
    path('buscar-folios/', BuscarFoliosEstatus.as_view(), name='buscar_folios'),
    path('estatus-folios/', ActualizarEstatusTransportista.as_view(), name='cambio_estatus'),

    path('po-lines/', get_po_lines, name='po_lines'),
    path('valida/po-lines/', validate_po_order, name='valida_po_lines'),

]

