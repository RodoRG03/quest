from ldap3 import Server, Connection, SIMPLE, ALL, SUBTREE

#from pyad import aduser


def validar_usuario(usuario, password):
    # Configura la conexión con tu servidor de Active Directory
    servidor = Server('098-26-21-AWS1', get_info=ALL)

    try:
        # Establece la conexión con el servidor de Active Directory
        conexion = Connection(servidor, user='QUIMMCO\\{}'.format(usuario), password=password, authentication=SIMPLE, auto_bind=True)

        # Si la conexión es exitosa, el usuario y la contraseña son válidos
        if conexion.bind():
            # Definir el filtro de búsqueda para el usuario
            search_filter = '(sAMAccountName={})'.format(usuario)

            # Realizar la búsqueda en el AD
            conexion.search('DC=corp,DC=quimmco,DC=com,DC=mx', search_filter, attributes=['displayName', 'mail', 'initials'], search_scope=SUBTREE)

            # Si se encuentran resultados, extraer la información del usuario
            if conexion.entries:
                entry = conexion.entries[0]
                info_usuario = {
                    'Nombre completo': entry.displayName.value,
                    'Correo electrónico': entry.mail.value,
                    'NoNomina': entry.initials.value,
                }
                return True, info_usuario
            else:
                return False, None
        else:
            return False, None

    except Exception as e:
        # Si hay un error, el usuario y/o la contraseña son inválidos
        print("Error de autenticación o búsqueda:", e)
        return False, None

def buscar_usuario_ldap(servidor, usuario_ad, password_ad, usuario_buscar):
    try:
        # Conectar al servidor de Active Directory
        server = Server(servidor, get_info=ALL)
        conn = Connection(server, user=usuario_ad, password=password_ad, auto_bind=True)

        # Definir el filtro de búsqueda para encontrar el usuario
        search_filter = '(sAMAccountName={})'.format(usuario_buscar)

        # Realizar la búsqueda
        conn.search('DC=corp,DC=quimmco,DC=com,DC=mx', search_filter,
                    attributes=['cn', 'displayName', 'mail', 'initials'], search_scope=SUBTREE)

        # Verificar si se encontraron resultados
        if conn.entries:
            entry = conn.entries[0]
            return {
                'CN': entry.cn.value,
                'Nombre completo': entry.displayName.value,
                'Correo electrónico': entry.mail.value,
                'NoNomina': entry.initials.value,
            }
        else:
            return None
    except Exception as e:
        print("Error al buscar usuario en LDAP:", e)
        return None