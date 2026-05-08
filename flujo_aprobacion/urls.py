from django.urls import path

from .views import FlujoAprobacionList, FlujoAprobacionDetail, OrdenesDetalleFlujoAprobacionDetail, \
    OrdenesDetalleFlujoAprobacionList, FlujoAprobacionOEList, FlujoAprobacionOEDetail, EnviarFlujoOrdenEntrada, \
    FlujoAprobacionOEPlanta, pagina_web_rechazada, pagina_web_aprobada, AprobadoresFlujoOrdenEntrada, \
    ReenviarPorAprobador, BuscarFlujo

urlpatterns = [
    path('aprobacion/', FlujoAprobacionList.as_view(), name='aprobacion-list'),
    path('aprobacion/<int:pk>/', FlujoAprobacionDetail.as_view(), name='aprobacion-detail'),
    path('ordenes-detalle-flujo/<int:pk>/', OrdenesDetalleFlujoAprobacionDetail.as_view(), name='ordenes-detalle-fllujo-detalle'),
    path('ordenes-detalle-flujo/', OrdenesDetalleFlujoAprobacionList.as_view(), name='ordenes-detalle-fllujo'),
    path('flujo-aprobacion-oe/', FlujoAprobacionOEList.as_view(), name='flujo_aprobacion_oe_list'),
    path('flujo-aprobacion-oe/<int:pk>/', FlujoAprobacionOEDetail.as_view(), name='flujo_aprobacion_oe_detail'),
    path('flujo-aprobacion-planta/<int:pk>/', FlujoAprobacionOEPlanta.as_view(), name='flujo_aprobacion_oe_planta'),
    path('envio-flujo-aprobacion-oe/', EnviarFlujoOrdenEntrada.as_view(),name='envio-aprobacion-oe-create'),
    path('aprobadores/', AprobadoresFlujoOrdenEntrada.as_view(),name='aprobadores'),
    path('orden-aprobada/', pagina_web_aprobada, name='aprobar_orden'),
    path('orden-rechazada/', pagina_web_rechazada, name='rechazar_orden'),

    path('ReenvioAprobador/', ReenviarPorAprobador.as_view(), name='test1'),
    path('busqueda-flujo/', BuscarFlujo.as_view(), name='bequeda-fo'),

]



