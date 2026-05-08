from django.urls import path
from .views import PerfilList, PerfilDetail, UsuarioList, UsuarioDetail, CustomUserLogin, PlantasUsuarioByno_nomina, \
    ModulosPerfilList, Valida_Nonomina, PlantasUsuarioCreateView, DeleteUsuario, PlantasUsuarioListView, ListarAreas, \
    PlantaList, PlantaDetail, ListarPlantasSingleSignOnMcx, EditarPlantasUsuario, UpdatePerfilView, \
    ListarPlantasEmbarquesSingleSignOnMcx

from .tests import ApisPruebas, CustomUserLogin2

#
# Usando path()
urlpatterns = [
    path('perfil/', PerfilList.as_view(), name='perfil-list'),
    path('perfil/<int:pk>/', PerfilDetail.as_view(), name='perfil-detail'),
    path('usuario/', UsuarioList.as_view(), name='usuario-list'),
    path('usuario/<int:pk>/', UsuarioDetail.as_view(), name='usuario-detail'),
    path('login/', CustomUserLogin.as_view(), name='custom-user-login'),
    path('Plantas/', PlantasUsuarioByno_nomina.as_view(), name='Plantas-Usuario'),
    path('Planta/<int:pk>/',PlantasUsuarioByno_nomina.as_view(),name='Get_Planta'),
    path('modulosperfil/', ModulosPerfilList.as_view(), name='modulosperfil-list'),
    path('validar_nomina/', Valida_Nonomina, name='valida-nonomina'),
    path('asignar_planta/',PlantasUsuarioCreateView.as_view(), name='asgnar-planta'),
    path('plantas_usuario/<str:NoNomina>/', PlantasUsuarioListView.as_view(), name='plantas_usuario_list'),
    path('deleteuser/',DeleteUsuario.as_view(), name='delete-user'),
    path('ListarAreas/',ListarAreas.as_view(), name='Listar-Areas'),
    path('planta/', PlantaList.as_view(), name='planta-list'),
    path('planta/<int:pk>/', PlantaDetail.as_view(), name='planta-detail'),
    path('editar-planta-usuario/', EditarPlantasUsuario.as_view(), name='notificacion-regreso'),
    path('plantasSingle/', ListarPlantasSingleSignOnMcx.as_view(), name='planta-Single'),
    path('plantas-embarques/', ListarPlantasEmbarquesSingleSignOnMcx.as_view(), name='plantas-embarques'),

    path('update-perfil/<str:NoNomina>/', UpdatePerfilView.as_view(), name='update-perfil'),

    # Pruebas
    path('ApisPruebas/',ApisPruebas.as_view(), name='Apis-u'),
    path('login2/',CustomUserLogin2.as_view(), name='Apis-Pruebas')
]

