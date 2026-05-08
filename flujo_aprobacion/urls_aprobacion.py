from django.urls import path

from .views import pagina_web_rechazada, pagina_web_aprobada

urlpatterns = [
    path('orden-aprobada/', pagina_web_aprobada, name='aprobar_orden'),
    path('orden-rechazada/', pagina_web_rechazada, name='rechazar_orden'),

]



