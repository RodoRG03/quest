from django.template.defaulttags import url
from django.urls import path
from .views import generar_reporte, export_transportistas

urlpatterns = [
    path('generar-reporte/<str:folio>/', generar_reporte, name='generar_reporte'),
    path('export/active-transportistas/', export_transportistas, name='export_active_transportistas'),
]
