# Create your views here.
from django.contrib.auth import authenticate
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from utils.ActiveDirectory import validar_usuario
from utils.responses import Responses
from .models import Perfil, CustomUser1, ModulosPerfil
from .serializers import Usuario1Serializer, ModuloLoginSerializer


class ApisPruebas(APIView):
    def post(self, request):
        try:
            NoNomina = request.data.get('NoNomina')

            # Verificar si el usuario ya existe
            if CustomUser1.objects.filter(NoNomina=NoNomina).exists():
                NoNomina = CustomUser1.objects.get(NoNomina=NoNomina)

                # Verificar si el usuario está desactivado
                if not NoNomina.activo:
                    # Reactivar el usuario
                    NoNomina.activo = True
                    NoNomina.save()
                    return Responses.success(data={'msg': 'Se Reactivó el usuario'})

                return Responses.error(data={'msg': 'El nombre de usuario ya está en uso'})

            # Obtener la instancia de Perfil utilizando el ID proporcionado en los datos de la solicitud
            first_name = request.data.get('first_name')
            last_name = request.data.get('last_name')

            perfil_id = request.data.get('id_perfil')
            perfil = Perfil.objects.get(pk=perfil_id)
            email = request.data.get('email')
            is_active = request.data.get('is_active')


            usuario = CustomUser1.objects.create(
                first_name=first_name,
                last_name=last_name,
                email=email,
                NoNomina=NoNomina,
                is_active=is_active,
                perfil=perfil

            )

            # Serializa el usuario creado para devolverlo como parte de la respuesta
            serializer = Usuario1Serializer(usuario)
            return Responses.success(data=serializer.data)

        except Exception as e:
            print(e)
            return Responses.error(data={'msg': 'Error en el servicio', 'ex': e.__str__()})

class CustomUserLogin2(APIView):
    def post(self, request):
        try:
            # Solo se pediran las contraseñas en activate directory
            username = request.data.get('username')
            password = request.data.get('password')

            es_valido, info_usuario = validar_usuario(username, password)

            # Verificar si la autenticación fue exitosa
            if es_valido:
                # Capturar el número de nómina del diccionario info_usuario
                numero_nomina = info_usuario['NoNomina'][0]
                print(f"Número de Nómina: {numero_nomina}")


            # Si el usuario está en Active Directory, intenta autenticarlo con Django
            usuario = CustomUser1.objects.get(NoNomina=numero_nomina)

            if not usuario:
                return Responses.error(data={'error': 'Credenciales inválidas'})

            # Si las credenciales son válidas, crea y devuelve los tokens
            refresh = RefreshToken.for_user(usuario)

            # Obtener el detalles del Usuario

            id_perfil = usuario.perfil_id

            modulos_activos = ModulosPerfil.objects.filter(id_perfil=id_perfil, activo=True)
            modulo_serializer = ModuloLoginSerializer(modulos_activos, many=True)

            return Responses.success(data={
                'NoNomina': usuario.NoNomina,
                'email': usuario.email,  # Puedes añadir otros campos según tus necesidades
                'perfil': id_perfil,
                'modulos_activos': modulo_serializer.data,
                'refresh': str(refresh),
                'access': str(refresh.access_token)
            })
        except Exception as e:
            print(e)
            return Responses.error(data={'error': 'Error en el servidor'})
