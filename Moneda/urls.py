
from django.urls import path
from .views import TipoMonedaList, TipoMonedaDetail, ControlPreciosListView, ControlPreciosDetailView

urlpatterns = [
    path('tipo_moneda/', TipoMonedaList.as_view(), name='tipo_moneda_list'),
    path('tipo_moneda/<int:pk>/', TipoMonedaDetail.as_view(), name='tipo_moneda_detail'),
    path('control-precios/', ControlPreciosListView.as_view(), name='control-precios-list'),
    path('control-precios/<int:pk>/', ControlPreciosDetailView.as_view(), name='control-precios-detail'),

]