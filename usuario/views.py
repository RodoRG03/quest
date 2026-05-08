# Create your views here.
from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework import generics
from rest_framework.views import APIView
#from utils.ActiveDirectory import validar_usuario
from OrdenEntrada.models import HorarioPlanta
from utils.responses import Responses
from .models import Perfil, Planta, PlantasUsuario, ModulosPerfil, CustomUser1, Modulos
from .serializers import PerfilSerializer, PlantaSerializer, \
    ModuloLoginSerializer, ModulosPerfilSerializer, Usuario1Serializer, PlantaSerializer2, UpdatePerfilSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import connection
from django.http import JsonResponse, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404


@receiver(post_save, sender=Perfil)
def crear_modulos_perfil(sender, instance, created, **kwargs):
    if created:
        # Obtener todos los módulos existentes
        modulos = Modulos.objects.all()

        # Crear una entrada en ModulosPerfil para cada módulo con estado inactivo
        for modulo in modulos:
            ModulosPerfil.objects.create(id_perfil=instance.id, id_modulo=modulo.id, activo=False)


class PerfilList(APIView):
    def get(self, request):
        try:
            perfil = Perfil.objects.all().order_by('id')
            serializer = PerfilSerializer(perfil, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'nombre' not in request.data:
                return Responses.error(data={'message': 'El campo nombre es requerido.'})
            if 'descripcion' not in request.data:
                return Responses.error(data={'message': 'El campo descripcion es requerido.'})

            nombre = request.data.get('nombre')
            descripcion = request.data.get('descripcion')

            perfil = Perfil.objects.create(nombre=nombre, descripcion=descripcion)

            serializer = PerfilSerializer(data=request.data)
            if serializer.is_valid():
                return Responses.success(data=serializer.data)
            return Responses.error(data={'message': 'Algo salio mal'})
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class PerfilDetail(APIView):
    def get_object(self, pk):
        try:
            return Perfil.objects.get(pk=pk)
        except Perfil.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El perfil proporcionado no existe.'})

    def get(self, request, pk):
        perfil = self.get_object(pk)
        serializer = PerfilSerializer(perfil)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            perfil = self.get_object(pk)

            nombre = request.data.get('nombre', perfil.nombre)
            descripcion = request.data.get('descripcion', perfil.descripcion)

            perfil.nombre = nombre
            perfil.descripcion = descripcion
            perfil.save()

            serializer = PerfilSerializer(perfil)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        # Verifica si el perfil es el administrador o el perfil de IT
        if pk in [1, 2]:
            # Devuelve una respuesta JSON indicando que el perfil no puede ser eliminado
            return Responses.error(data={'msg': 'No se puede eliminar el perfil administrador o de IT'})

        perfil = self.get_object(pk)
        perfil.delete()
        return Responses.deleted(status=204)


class UsuarioList(APIView):
    def get(self, request):
        try:
            # Filtrar los usuarios activos que son staff
            usuarios = CustomUser1.objects.filter(is_active=True)
            # Obtener el parámetro de consulta 'clave_planta' si existe

            clave_planta = request.query_params.get('clave_planta', None)
            if clave_planta:
                # Obtener la planta específica por su clave
                planta = get_object_or_404(Planta, id=clave_planta)

                # Obtener los registros de PlantasUsuario para la planta específica
                plantas_usuarios = PlantasUsuario.objects.filter(ClavePlanta=planta)

                # Extraer los NoNomina de esos registros
                no_nominas = plantas_usuarios.values_list('NoNomina', flat=True)

                # Filtrar los usuarios cuyo NoNomina está en la lista de no_nominas
                usuarios = usuarios.filter(NoNomina__in=no_nominas)
            serializer = Usuario1Serializer(usuarios, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            NoNomina = request.data.get('NoNomina')

            # Verificar si el usuario ya existe
            if CustomUser1.objects.filter(NoNomina=NoNomina).exists():
                NoNomina = CustomUser1.objects.get(NoNomina=NoNomina)

                # Verificar si el usuario está desactivado
                if not NoNomina.is_active:
                    # Reactivar el usuario
                    NoNomina.is_active = True
                    NoNomina.email = request.data.get('email')
                    NoNomina.name = request.data.get('name')
                    NoNomina.perfil = Perfil.objects.get(id=request.data.get('id_perfil'))
                    NoNomina.save()
                    return Responses.success(data={'msg': 'Se Reactivó el usuario'})

                return Responses.error(data={'msg': 'El Usuario ya esta registrado'})

            # Obtener la instancia de Perfil utilizando el ID proporcionado en los datos de la solicitud
            name = request.data.get('name')
            # last_name = request.data.get('last_name')

            perfil_id = request.data.get('id_perfil')

            perfil = Perfil.objects.get(pk=perfil_id)
            email = request.data.get('email')
            is_active = request.data.get('is_active')

            usuario = CustomUser1.objects.create(
                name=name,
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


class DeleteUsuario(APIView):

    def put(self, request):
        try:
            # Parsea el JSON de la solicitud
            data = request.data
            nomina = data.get('NoNomina')

            if not nomina:
                return Responses.error('Data', {'msg': 'No se proporcionó la NoNomina en la solicitud'})

            # Busca el usuario basado en NoNomina
            usuario = CustomUser1.objects.get(NoNomina=nomina, is_active=True)
            PlantasUsuario.objects.filter(NoNomina=nomina).delete()

            # Actualiza el campo is_active
            usuario.is_active = False
            usuario.save()

            return Responses.success(data={'msg': 'Usuario desactivado exitosamente'})
        except CustomUser1.DoesNotExist:
            return Responses.error('Data', {'msg': 'No se encontró el usuario con la NoNomina proporcionada'})
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request):
        try:

            # Parsea el JSON de la solicitud
            data = request.data
            nomina = data.get('NoNomina')
            planta = data.get('Plantas')
            get_user = CustomUser1.objects.get(NoNomina=nomina, is_active=True)

            if not nomina:
                return Responses.error('Data', {'msg': 'No se proporcionó la NoNomina en la solicitud'})

            # Busca el usuario basado en NoNomina
            usuario = CustomUser1.objects.get(NoNomina=nomina)

            # for planta in plantas:
            # get_detalle_planta = PlantasUsuario.objects.get(NoNomina=nomina, ClavePlanta_id=planta.get('id'))
            # Verificar si ya existe un aprobador para este perfil en esta planta
            if planta.get('activo'):

                aprobador_existente = PlantasUsuario.objects.filter(ClavePlanta_id=planta.get('id'), aprobador=True,
                                                                    id_perfil=get_user.perfil.id).exists()
                if aprobador_existente:
                    return Responses.error(data={"error": "Ya existe un aprobador para este perfil en esta planta."},
                                           status=401)

            aprobador = PlantasUsuario.objects.get(NoNomina=nomina, ClavePlanta_id=planta.get('id'))
            aprobador.aprobador = planta.get('activo')
            aprobador.perfil = usuario.perfil
            aprobador.save()
            print(aprobador.perfil.id)
            return Responses.success()
        except CustomUser1.DoesNotExist:
            return Responses.error('Data', {'msg': 'No se encontró el usuario con la NoNomina proporcionada'})
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e._str_()})


class UsuarioDetail(APIView):
    def get_object(self, pk):
        try:
            return CustomUser1.objects.get(pk=pk)
        except CustomUser1.DoesNotExist:
            return Responses.error(status=404, data={'message': 'El usuario proporcionado no existe.'})

    def get(self, request, pk):
        usuario = self.get_object(pk)
        serializer = Usuario1Serializer(usuario)
        return Responses.success(data=serializer.data)

    def delete(self, request, pk):
        usuario = self.get_object(pk)
        usuario.delete()
        return Responses.deleted(status=204)


class CustomUserLogin(APIView):

    def post(self, request):
        try:
            # Solo se pediran las contraseñas en activate directory
            username = request.data.get('username')
            password = request.data.get('password')

<<<<<<< HEAD
            es_valido, info_usuario = validar_usuario(username, password)

            # Verificar si la autenticación fue exitosa
            if es_valido:
                # Capturar el número de nómina del diccionario info_usuario
                numero_nomina = info_usuario['NoNomina']

            # Si el usuario está en Active Directory, intenta autenticarlo con Django
            usuario = CustomUser1.objects.get(NoNomina=numero_nomina)
=======

            # # Verificar si la autenticación fue exitosa
            # if es_valido:
            #     # Capturar el número de nómina del diccionario info_usuario
            #     numero_nomina = info_usuario['NoNomina'][0]
            #     print(f"Número de Nómina: {numero_nomina}")

            # Si el usuario está en Active Directory, intenta autenticarlo con Django
            usuario = CustomUser1.objects.get(NoNomina=username)
>>>>>>> embCamb

            if not usuario:
                return Responses.error(data={'error': 'Credenciales inválidas'})

            # Si las credenciales son válidas, crea y devuelve los tokens
            refresh = RefreshToken.for_user(usuario)

            # Obtener el detalles del Usuario

            id_perfil = usuario.perfil_id

            perfil = Perfil.objects.get(id=id_perfil).nombre

            modulos_activos = ModulosPerfil.objects.filter(id_perfil=id_perfil, activo=True)
            modulo_serializer = ModuloLoginSerializer(modulos_activos, many=True)
            aprobador = PlantasUsuario.objects.filter(NoNomina=usuario.NoNomina, aprobador=True, is_active=True)

            return Responses.success(data={
                'NoNomina': usuario.NoNomina,
                'username': usuario.name,
<<<<<<< HEAD
                'email': usuario.email,  # Puedes añadir otros campos según tus necesidades
=======
                'email': usuario.email,
>>>>>>> embCamb
                'perfil_id': id_perfil,
                'perfil': perfil,
                'modulos_activos': modulo_serializer.data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'aprobador': True if aprobador.exists() > 0 else False
            })
        except Exception as e:
            print(e)
            return Responses.error(data={'error': 'Error en el servidor'})

<<<<<<< HEAD
=======

>>>>>>> embCamb
class PlantasUsuarioByno_nomina(APIView):
    def get(self, request):
        try:
            # Obtener todas las plantas
            plantas = Planta.objects.filter(is_active=True).order_by('Planta')

            # Serializar las plantas
            serializer = PlantaSerializer2(plantas, many=True)

            return Responses.success(data=serializer.data)
        except Exception as e:
            return Responses.error(data={'error': 'Error en el servidor'})


class ModulosPerfilList(generics.ListCreateAPIView):
    serializer_class = ModulosPerfilSerializer

    def post(self, request, *args, **kwargs):
        # Obtener el id_perfil del cuerpo de la solicitud
        idperfil = request.data.get('id_perfil')

        # Filtrar objetos de ModulosPerfil por id_perfil
        queryset = ModulosPerfil.objects.filter(id_perfil=idperfil)

        # Serializar los objetos filtrados
        serializer = self.get_serializer(queryset, many=True)

        # Devolver la respuesta
        return Responses.success(data=serializer.data)

    def put(self, request, *args, **kwargs):
        # Obtener los datos del request
        idperfil = request.data.get('id_perfil')
        idmodulo = request.data.get('id_modulo')
        activo = request.data.get('activo')

        # Filtrar el objeto ModulosPerfil por id_perfil e id_modulo
        queryset = ModulosPerfil.objects.filter(id_perfil=idperfil, id_modulo=idmodulo)

        # Verificar si se encontraron resultados
        if queryset.exists():
            # Obtener el primer objeto de la consulta
            modulo_perfil = queryset.first()

            # Actualizar el campo activo
            modulo_perfil.activo = activo
            modulo_perfil.save()

            # Determinar el mensaje de respuesta
            message = "Módulo activado correctamente" if activo else "Módulo desactivado correctamente"

            return Responses.success(data={"message": message})
        else:
            return Responses.error(
                data={"message": "No se encontró ningún módulo con el id_perfil e id_modulo proporcionados"})


@csrf_exempt
def Valida_Nonomina(request):
    if request.method == 'GET':
        try:
            NoNomina = request.GET.get('NoNomina', "")

            Planta = request.GET.get('ClavePlanta', "")

            # Verificar si el NoNomina ya existe en CustomerUser
            if Planta:
                with connection.cursor() as cursor:
                    query = """
                        SELECT TRIM(NoNomina),
                               TRIM(Nombre),
                               TRIM(Correo),
                               TRIM(ClavePlanta)
                        FROM SingleSignOnMcx.dbo.TrabajadoresMcx
                        WHERE (TRIM(NoNomina) LIKE '%%' + %s + '%%' OR  
                               TRIM(Nombre) LIKE '%%' + TRIM(%s) + '%%')
                               AND Estatus = 1
                               AND TRIM(ClavePlanta) = TRIM(%s) 
                    """
                    cursor.execute(query, [NoNomina, NoNomina, Planta])  # Incluye Planta en la consulta
                    resultados = cursor.fetchall()
            else :
                if CustomUser1.objects.filter(NoNomina=NoNomina,is_active=True).exists():
                    return JsonResponse({
                        "status": 400,
                        "message": f"Usuario ya cuenta con accesos",
                        "data": {}
                    })
                with connection.cursor() as cursor:
                    query = """
                        SELECT TRIM(NoNomina),
                               TRIM(Nombre),
                               TRIM(Correo),
                               TRIM(ClavePlanta)
                        FROM SingleSignOnMcx.dbo.TrabajadoresMcx
                        WHERE (TRIM(NoNomina) LIKE '%%' + %s + '%%' OR  
                               TRIM(Nombre) LIKE '%%' + TRIM(%s) + '%%')
                               AND Estatus = 1
                    """
                    cursor.execute(query, [NoNomina, NoNomina])
                    resultados = cursor.fetchall()
            # Construir una lista de diccionarios
            data = []
            for row in resultados:
                data.append({
                    "NoNomina": row[0].strip() if row[0] else "",
                    "Nombre": row[1].strip() if row[1] else "",
                    "Correo": row[2].strip() if row[2] else "",
                    "ClavePlanta": row[3].strip() if row[3] else ""
                })

            return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({
                "status": 500,
                "message": "Error en el servicio",
                "data": {"error": str(e)}
            })

    else:
        return JsonResponse({
            "status": 400,
            "message": "Se esperaba una solicitud GET",
            "data": {}
        })

class PlantasUsuarioCreateView(APIView):
    def post(self, request):
        try:
            plantas_agregadas = []

            for planta_data in request.data.get('Plantas'):
                # Obtener datos de la planta actual
                no_nomina_id = planta_data.get('NoNomina')
                clave_planta_id = planta_data.get('ClavePlanta')

                # Obtener las instancias de CustomUser y Planta

                if not CustomUser1.objects.filter(NoNomina=no_nomina_id, is_active=True).exists():
                    return Responses.error(data={'error_message': 'NoNomina No Existe'})

                if not Planta.objects.filter(ClavePlanta=clave_planta_id, is_active=True).exists():
                    return Responses.error(data={'error_message': 'La planta no existe'})

                planta = Planta.objects.get(ClavePlanta=clave_planta_id, is_active=True)
                get_user = CustomUser1.objects.get(NoNomina=no_nomina_id)
                # Crear el objeto PlantasUsuario con las instancias obtenidas
                planta_usuario = PlantasUsuario.objects.create(
                    NoNomina=no_nomina_id,
                    ClavePlanta=planta,
                    id_perfil=get_user.perfil.id
                )

                # Agregar la planta agregada a la lista
                plantas_agregadas.append({
                    'NoNomina': no_nomina_id,
                    'ClavePlanta': clave_planta_id
                })

            # Devolver respuesta exitosa con las plantas agregadas
            return Responses.success(data=plantas_agregadas)

        except Planta.DoesNotExist:
            return Responses.error(data={'error': f"No existe una Planta con ClavePlanta {clave_planta_id}"},
                                   status=400)

        except Exception as e:
            # Devolver error en caso de excepción
            return Responses.error(data={'error': str(e)}, status=500)

    def get_object(self, pk):
        try:
            return Planta.objects.get(pk=pk, is_active=True)
        except Planta.DoesNotExist:
            return Responses.error(status=404, data={'message': 'Planta proporcionada no existe.'})


class PlantasUsuarioListView(APIView):
    def get(self, request, NoNomina):
        try:
            # Obtener el CustomUser basado en el NoNomina
            # custom_user = get_object_or_404(CustomUser, NoNomina=NoNomina)
            # user = CustomUser1.objects.get(NoNomina=NoNomina)
            # user.perfil_id
            # Obtener las plantas asignadas a ese CustomUser
            plantas_usuario = PlantasUsuario.objects.filter(NoNomina=NoNomina, is_active=True).order_by('ClavePlanta__Planta')
            # plantas = [pu.ClavePlanta for pu in plantas_usuario]

            # Serializar las plantas
            serializer = PlantaSerializer(plantas_usuario, many=True)

            return Responses.success(data=serializer.data)

        except Exception as e:
            # Devolver error en caso de excepción
            return Responses.error(data={'error': str(e)}, status=500)


class ListarAreas(APIView):
    def get(self, request):
        # Nombre del stored procedure
        sp_name = 'ListarAreasMcx'

        # Ejecutar el stored procedure
        with connection.cursor() as cursor:
            cursor.execute(f"EXEC {sp_name}")
            rows = cursor.fetchall()

        # Convertir los resultados en un formato JSON
        areas = [
            {
                'ClaveArea': row[0],
                'Area': row[1]
            }
            for row in rows
        ]

        return Responses.success(data=areas)

    def get_areas_dict(self):
        """
        Método auxiliar para obtener un diccionario de áreas
        """
        sp_name = 'ListarAreasMcx'

        with connection.cursor() as cursor:
            cursor.execute(f"EXEC {sp_name}")
            rows = cursor.fetchall()

        areas_dict = {
            str(row[0]): {
                'ClaveArea': row[0],
                'Area': row[1]
            }
            for row in rows
        }

        return areas_dict

class PlantaList(APIView):
    def get(self, request):
        try:
            planta = Planta.objects.all().order_by('id')
            serializer = PlantaSerializer(planta, many=True)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def post(self, request):
        try:
            if 'planta' not in request.data:
                return Responses.error(data={'message': 'El campo planta es requerido.'})
            if 'clave_planta' not in request.data:
                return Responses.error(data={'message': 'El campo clave_planta es requerido.'})

            planta = request.data.get('planta')
            clave = request.data.get('clave_planta')
            queryset = None
            if not Planta.objects.filter(Planta=planta, ClavePlanta=clave).exists():
                queryset = Planta.objects.create(Planta=planta, ClavePlanta=clave)

                planta_horario = HorarioPlanta.objects.create(hora_inicio='08:00:00:00',
                                                              hora_fin='20:00:00:00',
                                                              planta_id=queryset.id,
                                                              is_active=True)
            else:
                queryset = Planta.objects.get(Planta=planta, ClavePlanta=clave)

                queryset.is_active = True
                queryset.save()

            # planta = Planta.objects.create(Planta=planta, ClavePlanta=clave)

            serializer = PlantaSerializer2(queryset)
            return Responses.success(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})


class PlantaDetail(APIView):
    def get_object(self, pk):
        try:
            return Planta.objects.get(pk=pk, is_active=True)
        except Planta.DoesNotExist:
            return Responses.error(status=404, data={'message': 'La planta proporcionado no existe.'})

    def get(self, request, pk):
        planta = self.get_object(pk)
        serializer = PlantaSerializer(planta)
        return Responses.success(data=serializer.data)

    def put(self, request, pk):
        try:
            planta = self.get_object(pk)

            request_clave_planta = request.data.get('clave_planta')
            request_planta = request.data.get('planta')

            planta.Planta = request_planta
            planta.ClavePlanta = request_clave_planta
            planta.save()

            serializer = PlantaSerializer(planta)

            return Responses.updated(data=serializer.data)
        except Exception as e:
            print(e)
            return Responses.error('Data', {'msg': 'Error en el servicio', 'ex': e.__str__()})

    def delete(self, request, pk):
        planta = self.get_object(pk)
        planta.is_active = False
        planta.save()
        planta_horario = HorarioPlanta.objects.filter(planta_id=pk, is_active=True).update(is_active=False)
        return Responses.deleted(status=204)


class EditarPlantasUsuario(APIView):
    def put(self, request):
        try:
            nomina = request.data.get('nomina')
            clave_planta = request.data.get('claveplanta_id')
            activo = request.data.get('is_active')

            message = ''

            if activo:
                message = 'Se agregó la planta satisfactoriamente.'
            else:
                message = 'Se elimino correctamente la planta.'

            # validar si existe el usuario
            if not CustomUser1.objects.filter(NoNomina=nomina, is_active=True).exists():
                return Responses.error(data={"msg": f"El usuario proporcionado no existe."})

            get_user = CustomUser1.objects.get(NoNomina=nomina, is_active=True)

            # validar si existe la planta
            if PlantasUsuario.objects.filter(NoNomina=nomina, ClavePlanta_id=clave_planta).exists():

                if get_user.perfil.id == 6 and PlantasUsuario.objects.filter(NoNomina=nomina, is_active=True).exists() and activo == True:

                    return Responses.error(
                        data={"msg": "El perfil de Vigilante solo puede tener una planta asignada."})

                else:
                    get_planta_usuario = PlantasUsuario.objects.get(NoNomina=nomina, ClavePlanta_id=clave_planta)
                    get_planta_usuario.is_active = activo
                    get_planta_usuario.save()

            else:
                if get_user.perfil.id == 6 and PlantasUsuario.objects.filter(NoNomina=nomina, is_active=True).exists():
                    plantas_asignadas = PlantasUsuario.objects.filter(NoNomina=nomina, is_active=True)

                    # Si ya tiene una planta activa, no permitir agregar más
                    if plantas_asignadas.exists() and activo:
                        return Responses.error(
                            data={"msg": "El perfil de Vigilante solo puede tener una planta asignada."})

                else:

                    planta_usuario = PlantasUsuario.objects.create(NoNomina=nomina,
                                                                   ClavePlanta_id=clave_planta,
                                                                   aprobador=False,
                                                                   id_perfil=get_user.perfil.id,
                                                                   is_active=activo)
                return Responses.updated(data={'message': message})

            return Responses.updated(data={'message': message})
        except Exception as e:
            return Responses.error(data={"error": f"Error en el servicio: {str(e)}"}, status=500)


class ListarPlantasSingleSignOnMcx(APIView):
    def get(self, request):
        # Nombre del procedimiento almacenado
        sp_name = 'ListarPlantasMcx'

        # Ejecutar el procedimiento almacenado
        with connection.cursor() as cursor:
            cursor.execute(f"EXEC {sp_name}")
            rows = cursor.fetchall()

        # Convertir los resultados en un formato JSON
        plantas = [
            {
                'ClavePlanta': row[0],
                'PlantaQuestum': row[1]
            }
            for row in rows
        ]

        return Responses.success(data=plantas)



class ListarPlantasEmbarquesSingleSignOnMcx(APIView):
    def get(self, request):
        # Nombre del procedimiento almacenado
        sp_name = 'ListarPlantasMcxEmbarques'

        # Ejecutar el procedimiento almacenado
        with connection.cursor() as cursor:
            cursor.execute(f"EXEC {sp_name}")
            rows = cursor.fetchall()

        # Convertir los resultados en un formato JSON
        plantas = [
            {
                'ClavePlanta': row[0],
                'PlantaQuestum': row[1],
                'ClavePlantaQues': row[2],
                'OrganizationCode': row[3]
            }
            for row in rows
        ]

        return Responses.success(data=plantas)

class UpdatePerfilView(APIView):

    def put(self, request, NoNomina):
        try:
            # Obtener el usuario por NoNomina
            user = CustomUser1.objects.get(NoNomina=NoNomina)
        except CustomUser1.DoesNotExist:
            return Responses.error(data={"error": "User not found"})

        # Validar y actualizar el perfil del usuario
        serializer = UpdatePerfilSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()

            # Obtener el nuevo perfil después de la actualización
            new_perfil_id = serializer.validated_data.get('perfil')

            # Actualizar el perfil en PlantasUsuario para el mismo NoNomina
            PlantasUsuario.objects.filter(NoNomina=NoNomina).update(id_perfil=new_perfil_id.id, aprobador=0)

            return Responses.success(serializer.data)

        return Responses.error(serializer.errors)