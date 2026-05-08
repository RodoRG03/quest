from django.urls import path
from .views import EmbarqueListView, EmbarqueDetailView, TransportistaList, TransportistaDetail, TamanoUnidadesList, \
    TamanoUnidadesDetail, EmpaqueList, EmpaqueDetail, IncotermListCreateAPIView, IncotermDetailAPIView, \
    DocumentosClientesAPIView, DocumentosClientesDetailAPIView, ClienteContenedoresAPIView, \
    ClienteContenedoresDetailAPIView, FacturacionEmpaqueDetailAPIView, FacturacionEmpaqueAPIView, EstandarPackAPIView, \
    EstandarPackDetailAPIView, ProveedorAPIView, ClientesAPIView, ProcesosAPIView, ProcesosDetailAPIView, \
    CertificadoOrigenAPIView, DocumentosPorClienteAPIView, CertificadoOrigenDetailAPIView, validate_customer_number, \
    get_pedido_venta, EncabezadoEmbarqueAPIView, availability_query, EncabezadoEmbarqueDetailView, ItemQRAPIView, \
    DetalleEmbarqueAPIView, ItemQRDetailAPIView, DetalleEmbarqueDetailAPIView, DocumentosByClientePlantaAPIView, \
    ListFilesFacturaXMLAPIView, UpdateEstatusEmbarquesAPIView, MotivosFotografiaAPIView, FotografiaListAPIView, \
    FotografiaDetailAPIView, InformacionDocumentosListAPIView, InformacionDocumentosDetailAPIView, NotificacionEmbarque, \
    get_items_empaque, get_items_servicio, availability_query_items, CatalogoLeyendaAPIView, \
    CatalogoLeyendaDetailAPIView, EncabezadoEmbarqueStdpackAPIView, FileView, generar_reporte, get_oracle_data, \
    EncabezadoConfEmpAPIView  # , BillOfLadingPDFView
    SFTPListarArchivosPorFolioAPIView, SFTPDescargarArchivoAPIView, CancelarEmbarqueView, ListFilesFacturaXMLAPIView, \
    MotivosFotografiaAPIView, FotografiaListAPIView, FotografiaDetailAPIView, FileVigilanciaListAPIView, \
    InformacionDocumentosListAPIView, InformacionDocumentosDetailAPIView, UpdateEstatusEmbarquesAPIView, \
    NotificacionEmbarque, get_items_empaque, get_items_servicio, availability_query_items, CatalogoLeyendaAPIView, \
    CatalogoLeyendaDetailAPIView, EncabezadoEmbarqueStdpackAPIView, EncabezadoConfEmpAPIView, FileView, \
    generar_reporte, get_oracle_data, export_transportistas, export_transportistas2, export_transportistas3, \
    item_std_query, get_items_emp_std, ItemQRValidate

urlpatterns = [
    path('AddEmbarques/', EmbarqueListView.as_view(), name='embarque-list'),
    path('ListaEmbarques/<str:folio>/', EmbarqueDetailView.as_view()),
    path('EmbarqueDetalle/<str:folio>/', EmbarqueDetailView.as_view(), name='embarque-detail'),

    #
    path('transportista/', TransportistaList.as_view(), name='embarque-transportista'),
    path('transportista/<int:pk>/', TransportistaDetail.as_view(), name='embarque-transportista-detail'),
    path('tamaño_unidad/', TamanoUnidadesList.as_view(), name='tamaño-unidad-list'),
    path('tamaño_unidad/<int:pk>/', TamanoUnidadesDetail.as_view(), name='tamaño-unidad-detail'),
    path('empaque/', EmpaqueList.as_view(), name='empaque-list'),
    path('empaque/<int:pk>/', EmpaqueDetail.as_view(), name='empaque-detail'),

    # crud incoterm
    path('incoterms/', IncotermListCreateAPIView.as_view(), name='incoterm-list-create'),
    path('incoterms/<int:pk>/', IncotermDetailAPIView.as_view(), name='incoterm-detail'),

    # documentos crud
    path('documentos-clientes/', DocumentosClientesAPIView.as_view(), name='documentos-clientes'),
    path('documentos-clientes/<int:pk>/', DocumentosClientesDetailAPIView.as_view(), name='documentos-clientes-detail'),

    # filtro por cliente y planta (docuemntos por cliente)
    path('documentos-clientes-planta/', DocumentosByClientePlantaAPIView.as_view(), name='documentos-clientes-planta'),

    # cliente contenedor
    path('cliente-contenedor/', ClienteContenedoresAPIView.as_view(), name='documentos-clientes'),
    path('cliente-contenedor/<int:pk>/', ClienteContenedoresDetailAPIView.as_view(), name='documentos-clientes-detail'),

    # cliente contenedor
    path('facturacion-empaque/', FacturacionEmpaqueAPIView.as_view(), name='documentos-clientes'),
    path('facturacion-empaque/<int:pk>/', FacturacionEmpaqueDetailAPIView.as_view(), name='documentos-clientes-detail'),

    # estandar pack
    path('estandar-pack/', EstandarPackAPIView.as_view(), name='estandar-pack-list'),
    path('estandar-pack/<int:pk>/', EstandarPackDetailAPIView.as_view(), name='estandar-pack-detail'),

    path('proveedores/', ProveedorAPIView.as_view(), name='proveedor-list'),
    path('proveedores/<int:pk>/', ProveedorAPIView.as_view(), name='proveedor-detail'),

    path('clientes/', ClientesAPIView.as_view(), name='clientes-list'),
    path('clientes/<int:pk>/', ClientesAPIView.as_view(), name='clientes-detail'),

    path('procesos/', ProcesosAPIView.as_view(), name='procesos-list'),
    path('procesos/<int:pk>/', ProcesosDetailAPIView.as_view(), name='procesos-detail'),

    # crud de encabezado de certificado
    path('certificado/', CertificadoOrigenAPIView.as_view(), name='certificado-list'),
    path('certificado/<int:pk>/', CertificadoOrigenDetailAPIView.as_view(), name='certificado-detail'),

    # listar certificados por cliente
    path('documentos/<str:customer_number>/', DocumentosPorClienteAPIView.as_view(), name='documentos-por-cliente'),
    path('documentos/', DocumentosPorClienteAPIView.as_view(), name='editar-eliminar-documento'),

    # validar customer number oracle
    path('validar-customer-number/', validate_customer_number, name='validar-customer-number'),

    # consultar pedido de venta
    path('get-pedido-venta/', get_pedido_venta, name='get-pedido-venta'),
    path('availability-query/', availability_query, name='availability_query'),

    # crud de encabezado de embarques
    path('encabezado-embarque/', EncabezadoEmbarqueAPIView.as_view(), name='encabezado-embarque'),
    path('encabezado-embarque/<str:folio>/', EncabezadoEmbarqueDetailView.as_view(), name='encabezado-embarque-detail'),

    # cancelar embarque
    path('cancelar-embarque/<str:folio>/', CancelarEmbarqueView.as_view(), name='cancelar-embarque'),

    # item qr
    path('item-qr/', ItemQRAPIView.as_view(), name='item-qr-list'),
    path('item-qr/<int:pk>/', ItemQRDetailAPIView.as_view(), name='item-qr-detail'),

    # detalle del embarque
    path('detalle-embarque/', DetalleEmbarqueAPIView.as_view(), name='detalle-embarque-list'),
    path('detalle-embarque/<int:pk>/', DetalleEmbarqueDetailAPIView.as_view(), name='detalle-embarque-detail'),

    # listar archivos factura y xml por folio
    path('list-files-or/', ListFilesFacturaXMLAPIView.as_view(), name='list-files-or'),

    # motivo fotografia
    path('motivo-fotografia/', MotivosFotografiaAPIView.as_view(), name='motivo-fotografia-list'),

    # crud fotografias
    path('fotografias/', FotografiaListAPIView.as_view(), name='fotografia-list'),
    path('fotografias/<int:pk>/', FotografiaDetailAPIView.as_view(), name='fotografia-detail'),

    # listar archivos vigilancia
    path('files-vigilancia/', FileVigilanciaListAPIView.as_view(), name='vigilancia-files-list'),

    # info documentos
    path('info-documentos/', InformacionDocumentosListAPIView.as_view(), name='info-documentos'),
    path('info-documentos/<int:pk>/', InformacionDocumentosDetailAPIView.as_view(), name='info-documentos-detail'),

    # listar archivos factura y xml por folio
    path('list-files-or/', ListFilesFacturaXMLAPIView.as_view(), name='list-files-or'),

    # cambio de estatus
    path('cambio-estatus/', UpdateEstatusEmbarquesAPIView.as_view(), name='cambio-estatus-list'),

    # notificacion embarque
    path('notificacion-embarque/', NotificacionEmbarque.as_view(), name='notificacion-embarque'),

    # get items empaque
    path('get-items-empaque/', get_items_empaque, name='get-items-empaque'),

    #get item servicios
    path('get-items-servicio/', get_items_servicio, name='get-items-servicio'),

    # get item servicios
    path('get-items-availability/', availability_query_items, name='get-items-availability'),

    # catalogo leyenda
    path('catalogo-leyenda/', CatalogoLeyendaAPIView.as_view(), name='catalogo-leyenda-list'),
    path('catalogo-leyenda/<int:pk>/', CatalogoLeyendaDetailAPIView.as_view(), name='catalogo-leyenda-detail'),

    path('stdpack-encabezado/<str:folio>/', EncabezadoEmbarqueStdpackAPIView.as_view(), name='stdpack-encabezado'),
    path('confEmp-encabezado/<str:folio>/', EncabezadoConfEmpAPIView.as_view(), name='confEmp-encabezado'),

    path('api/file/', FileView.as_view(), name='file-view'),

    #Generar reportes x tipo
    path('generar-reporte/<str:folio>/<int:tipo>/', generar_reporte, name='generar_reporte'),
    path('generar-reporte/<str:folio>/<int:tipo>/<str:nomina>/', generar_reporte, name='generar_reporte'),

    # consultar oracle data
    path('get-oracle-data/', get_oracle_data, name='get-oracle-data'),
    # bill of lading
    #path('bill-of-lading/', BillOfLadingPDFView.as_view(), name='bill-of-lading'),

    # Excel
    path('excel1/', export_transportistas, name='excel1'),
    path('excel2/', export_transportistas2, name='excel2'),
    path('excel3/', export_transportistas3, name='excel3'),

    path(
        "sftp/facturas/",
        SFTPListarArchivosPorFolioAPIView.as_view(),
        name="sftp-listar-archivos-folio"
    ),
    path(
        "sftp/facturas/descargar/",
        SFTPDescargarArchivoAPIView.as_view(),
        name="sftp-descargar-archivo"
    ),

    path('item-std-value/', item_std_query, name='item-standard-pack'),
    path('item-emp-std/', get_items_emp_std, name='item-emp-standard-pack'),

    # item qr
    path('item-qr-validate/', ItemQRValidate.as_view(), name='item-qr-list'),
]
