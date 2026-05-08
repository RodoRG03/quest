import os
from django.db import models
from django.utils.timezone import now


class Embarques(models.Model):
    folio = models.CharField(max_length=50)
    placas = models.CharField(max_length=50, null=True)
    sello = models.CharField(max_length=60, null=True)
    caja = models.CharField(max_length=50, null=True)
    linea_transportista = models.CharField(max_length=51, null=True)
    nombre_operador = models.CharField(max_length=100, null=True)
    peso = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    autorizacion_semarnat = models.CharField(max_length=50, null=True)
    permiso_comunicaciones = models.CharField(max_length=50,null=True)


# catalogo Tranportista
class TransportistaEmbarques(models.Model):
    Operating_Unit = models.CharField(max_length=30)
    planta_nombre = models.CharField(max_length=60, null=True, blank=True)
    Transportista = models.CharField(max_length=60)
    Nombre_corto = models.CharField(max_length=30, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class TamanoUnidades(models.Model):
    Unit = models.CharField(max_length=60, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class Incoterm(models.Model):
    Operating_Unit = models.CharField(max_length=30)
    Planta = models.CharField(max_length=60, null=True, blank=True)
    Customer_Contact = models.CharField(max_length=60)
    Customer_Phone_Number = models.CharField(max_length=30)
    Customer_number = models.CharField(max_length=30)
    Customer_Mobile_Number = models.CharField(max_length=10, null=True, blank=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class DocumentosClientes(models.Model):
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)
    Planta = models.CharField(max_length=30, null=True, blank=True)
    Customer_number = models.CharField(max_length=30, null=True, blank=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True)
    Certificado_Origen = models.BooleanField(default=False)
    Factura_Fiscal = models.BooleanField(default=False)
    Packing = models.BooleanField(default=False)
    Hoja_Instruccion = models.BooleanField(default=False)
    Factura_Contenedores = models.BooleanField(default=False)
    Hoja_Fedex = models.BooleanField(default=False)
    Carta_Porte = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)


class Empaque(models.Model):
    Descripcion = models.TextField()
    Medida = models.CharField(max_length=60, null=True, blank=True)
    Peso = models.CharField(max_length=20, null=True, blank=True)
    Unidad = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)


class ClienteContenedores(models.Model):
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    Customer_Number = models.CharField(max_length=30, null=True, blank=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True) # Cliente
    Container = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)


class FacturacionEmpaque(models.Model):
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    Customer_Number = models.CharField(max_length=30, null=True, blank=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True) # Cliente
    Facturation = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)


class EstandarPack(models.Model):
    Customer_Number = models.CharField(max_length=30, null=True, blank=True)
    Cliente = models.CharField(max_length=60, null=True, blank=True)
    ItemM1 = models.CharField(max_length=60, null=True, blank=True)
    Peso = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    Linea = models.CharField(max_length=30, null=True, blank=True)
    Parte = models.CharField(max_length=30, null=True, blank=True)
    ItemM2 = models.CharField(max_length=60, null=True, blank=True)
    Pz = models.CharField(max_length=60, null=True, blank=True)
    #TipoEmp = models.ForeignKey(Empaque, on_delete=models.SET_NULL,null=True)
    Cantidad = models.CharField(max_length=60, null=True, blank=True)
    itemEmp = models.CharField(max_length=60, null=True)
    Item_Description = models.TextField(null=True)
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)  # org code
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class Proveedor(models.Model):
    proveedor = models.CharField(max_length=250, null=True, blank=True)
    razon_social = models.CharField(max_length=250, null=True, blank=True)
    rfc_proveedor = models.CharField(max_length=60, null=True, blank=True)
    telefono = models.CharField(max_length=10,  null=True, blank=True)
    contacto = models.CharField(max_length=255, null=True, blank=True)
    codigo_postal = models.CharField(max_length=30, null=True, blank=True)
    direccion = models.CharField(max_length=255, null=True, blank=True)
    ciudad = models.CharField(max_length=60, null=True, blank=True)
    estado = models.CharField(max_length=60, null=True, blank=True)
    pais = models.CharField(max_length=60, null=True, blank=True)
    correo = models.CharField(max_length=60, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class Clientes(models.Model):
    Customer_number = models.CharField(max_length=30, null=True, blank=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True)
    idProv = models.ForeignKey(Proveedor, on_delete=models.SET_NULL, null=True, related_name='clientes')
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)  # org code
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    is_active = models.BooleanField(default=True)


class Procesos(models.Model):
    Proceso = models.CharField(max_length=60, null=True, blank=True)
    Items = models.TextField(null=True, blank=True)
    idCliente = models.ForeignKey(Clientes, on_delete=models.PROTECT, related_name='procesos')
    is_active = models.BooleanField(default=True)


class CertificadoOrigen(models.Model):
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True) # org code
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    Customer_Number = models.CharField(max_length=30, null=True, blank=True)
    Fecha_Creacion = models.DateField(null=True, blank=True)
    Fecha_Vencimiento = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True)


def adjunto_file_path(instance, filename):
    # Construye la ruta del archivo
    customer_number = instance.certificado.Customer_Number
    org_code = instance.certificado.Operating_Unit
    return os.path.join('EmbarquesFiles', 'Certificados', org_code, customer_number, filename)


class Documento(models.Model):
    certificado = models.ForeignKey(CertificadoOrigen, related_name='documentos', on_delete=models.PROTECT)
    documento = models.FileField(upload_to=adjunto_file_path)
    tipo_doc = models.IntegerField(default=1) # 1 - certificado, 2 - carta porte
    is_active = models.BooleanField(default=True)


class CatalogoLeyenda(models.Model):
    Operating_Unit = models.CharField(max_length=30, null=True, blank=True)  # org code
    planta_nombre = models.CharField(max_length=30, null=True, blank=True)
    Customer_Number = models.CharField(max_length=30, null=True, blank=True)
    ItemPT = models.CharField(max_length=30, null=True, blank=True)
    Leyenda_Comercio = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    Clientes = models.CharField(max_length=60, null=True, blank=True)


def adjunto_file_path(instance, filename):
    # Construye la ruta del archivo
    customer_number = instance.certificado.Customer_Number
    org_code = instance.certificado.Operating_Unit
    return os.path.join('EmbarquesFiles', 'Certificados', org_code, customer_number, filename)

class Documento(models.Model):
    certificado = models.ForeignKey(CertificadoOrigen, related_name='documentos', on_delete=models.PROTECT)
    documento = models.FileField(upload_to=adjunto_file_path)
    is_active = models.BooleanField(default=True)


# catalogo precargado
class EstatusEmbarques(models.Model):
    nombre = models.CharField(max_length=40)
    descripcion = models.TextField()


class EncabezadoEmbarque(models.Model):
    folio = models.CharField(max_length=60, null=True, blank=True) # planta-fecha_consecutivo
    factura = models.CharField(max_length=60, null=True, blank=True)
    estatus = models.ForeignKey(EstatusEmbarques, on_delete=models.SET_NULL, null=True)
    billTo = models.CharField(max_length=40, null=True, blank=True)
    customer = models.CharField(max_length=360)
    customer_number = models.CharField(max_length=30)
    exportacion = models.CharField(max_length=10, null=True, blank=True)
    incoterm = models.CharField(max_length=30, null=True, blank=True)
    ordenC = models.CharField(max_length=50, null=True, blank=True)
    pedido = models.IntegerField() # no pedido
    planta = models.CharField(max_length=30, null=True, blank=True) # organization code
    sales_rep = models.CharField( max_length=240, null=True, blank=True)
    shipTo = models.CharField(max_length=50, null=True, blank=True)
    tipo_pedido = models.CharField(max_length=50)
    warehouse = models.CharField(max_length=10, null=True, blank=True)
    fecha_creacion = models.DateField(auto_now_add=True)
    create_by = models.CharField(max_length=60, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    #subinventary  = models.CharField(max_length=150, null=True, blank=True)
    sello = models.CharField(max_length=255, null=True, blank=True)
    transporte = models.ForeignKey(TransportistaEmbarques, on_delete=models.SET_NULL, null=True)
    num_realese = models.CharField(max_length=50, null=True, blank=True)
    caja = models.CharField(max_length=50, null=True, blank=True)
    LO_reference = models.CharField(max_length=50, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    create_by = models.CharField(max_length=60, null=True, blank=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(max_length=60, null=True)
    stdpack = models.BooleanField(default=False, null=True)
    confirm_std  = models.BooleanField(default=False, null=True)
    BANDERA = (
        ('F', 'Facturable'),
        ('C', 'Contenedor Retornable'),
    )
    bandera = models.CharField(choices=BANDERA, max_length=2, null=True)
    pais = models.CharField(max_length=60, null=True, blank=True)
    observaciones = models.TextField(null=True, blank=True)
    confEmp = models.BooleanField(default=False, null=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.folio:
            # Obtener el año actual
            current_year = now().year
            
            # Filtrar los registros por planta y año actual
            last_folio = EncabezadoEmbarque.objects.filter(
                planta=self.planta,
                fecha_creacion__year=current_year
            ).order_by('-id').first()

            # Generar el consecutivo
            if last_folio and last_folio.folio:
                # Extraer el último consecutivo del folio
                last_consecutivo = int(last_folio.folio.split('_')[-1])
                new_consecutivo = last_consecutivo + 1
            else:
                new_consecutivo = 1

            # Formatear el folio como planta_fechaactual_consecutivo
            fecha_actual = now().strftime('%Y%m%d')
            self.folio = f"{self.planta}_{fecha_actual}_{new_consecutivo:06d}"

        super().save(*args, **kwargs)


class ItemQR(models.Model):
    folio = models.CharField(max_length=60, null=True, blank=True) # folio encabezado
    folio_qr = models.CharField(max_length=60, null=True, blank=True)
    parte = models.CharField(max_length=60, null=True, blank=True)
    cantidad = models.IntegerField()
    fecha = models.CharField(max_length=100, null=True)
    is_active = models.BooleanField(default=True)


class DetalleEmbarque(models.Model):
    #header_id = models.IntegerField()
    folio = models.CharField(max_length=60, null=True, blank=True) # folio encabezado
    cantidad = models.IntegerField()
    comentarios = models.TextField(null=True, blank=True)
    disponibilidad = models.BooleanField()
    locator = models.CharField(max_length=255, null=True, blank=True)
    parte = models.CharField(max_length=60, null=True, blank=True)
    subinventary = models.CharField(max_length=150, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    TIPOS = (
        ('I', 'Item'),
        ('E', 'Empaquetado'),
        ('S', 'Servicio'),)
    tipo = models.CharField(choices=TIPOS, max_length=2, null=True)
    BANDERA = (
        ('F', 'Facturable'),
        ('C', 'Contenedor Retornable'),
    )
    bandera = models.CharField(choices=BANDERA, max_length=2, null=True)
    descripcion = models.TextField(null=True, blank=True)
    peso = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    um = models.CharField(max_length=60, null=True, blank=True) #unidad medida
    itemEmb = models.CharField(max_length=60, null=True, blank=True) # item maquinado
    cantidadStd = models.IntegerField(null=True) # piezas por tarima
    precio = models.DecimalField(max_digits=18, decimal_places=2, null=True)


class MotivosFotografia(models.Model):
    motivo = models.CharField(max_length=100, null=True, blank=True)
    submodulo = models.CharField(max_length=100, null=True, blank=True)
    tipo = models.CharField(max_length=100, null=True, blank=True)
    is_active = models.BooleanField(default=True)


def adjunto_file_path_fotografia(instance, filename):
    # Construye la ruta del archivo
    folio = instance.folio
    return os.path.join('EmbarquesFiles', 'Fotografias', folio, filename)


class Fotografia(models.Model):
    folio = models.CharField(max_length=60)
    motivo = models.ForeignKey(MotivosFotografia, on_delete=models.PROTECT, null=True)
    archivo = models.FileField(upload_to=adjunto_file_path_fotografia, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    create_by = models.CharField(max_length=60, null=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(max_length=60, null=True)
    is_active = models.BooleanField(default=True)


class InformacionDocumentos(models.Model):
    embarque = models.CharField(max_length=60) # folio de embarque
    tipo = models.CharField(max_length=60)
    scac = models.CharField(max_length=60)
    transportista = models.CharField(max_length=60)
    transporte = models.IntegerField(null=True) # id trns
    unidad = models.IntegerField(null=True) # id tamanos de unindad
    caja = models.CharField(max_length=60)
    trailer = models.CharField(max_length=60)
    stdpack = models.BooleanField(default=False)
    std = models.CharField(max_length=60)
    separadores = models.CharField(max_length=60, null=True)
    tarima = models.CharField(max_length=60, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    create_by = models.CharField(max_length=60, null=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(max_length=60, null=True)
    confirmado = models.BooleanField(default=False)
    placas = models.CharField(max_length=60, null=True, blank=True)
    fraccion = models.CharField(max_length=60, null=True, blank=True)
    pitex = models.CharField(max_length=60, null=True, blank=True)



