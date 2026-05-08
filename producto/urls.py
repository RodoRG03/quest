from django.urls import path
from .views import consulta_items_ebs

#
# Usando path()
urlpatterns = [
    path('consultar_items_ebs/', consulta_items_ebs, name='consultar_items_ebs'),

]

