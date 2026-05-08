
from django.contrib import admin
from django.urls import path,include

from django.conf.urls.static import static
from rest_framework_swagger.views import get_swagger_view
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions
from django.conf import settings
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)



schema_view = get_schema_view(
    openapi.Info(
        title="Questum",
        default_version='v1',),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('user/', include('usuario.urls')),
    path('producto/', include('producto.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('flujo/', include('flujo_aprobacion.urls')),
    path('OrdenSalida/', include('OrdenSalida.urls')),
    path('OrdenesEntrada/', include('OrdenEntrada.urls')),
    path('Moneda/', include('Moneda.urls')),
    path('Embarques/', include('Embarques.urls')),
    path('Reportes/', include('Reportes.urls')),
    path('docs/', schema_view.with_ui('swagger', cache_timeout=0),name='schema-swagger-ui'),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

    urlpatterns += static(settings.FACTURAS_URL, document_root=settings.FACTURAS_DIRECTORY)
    