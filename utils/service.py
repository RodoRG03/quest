import os
import posixpath
import paramiko


class SFTPFacturasService:
    HOST = "QuimmcoEMNLB-04ba45977169d3c6.elb.us-east-1.amazonaws.com"
    PORT = 22
    USERNAME = "sftpfactemb"
    PASSWORD = "Cpe]6U,Y"
    BASE_PATH = "/FACTURAS_EMBARQUES"

    def __init__(self):
        self.transport = None
        self.sftp = None

    def connect(self):
        self.transport = paramiko.Transport((self.HOST, self.PORT))
        self.transport.connect(username=self.USERNAME, password=self.PASSWORD)
        self.sftp = paramiko.SFTPClient.from_transport(self.transport)
        return self.sftp

    def close(self):
        try:
            if self.sftp:
                self.sftp.close()
        finally:
            if self.transport:
                self.transport.close()

    def build_folio_path(self, folio: str) -> str:
        folio = (folio or "").strip()
        if not folio:
            raise ValueError("El folio es requerido")

        # evita rutas peligrosas
        if ".." in folio or "/" in folio or "\\" in folio:
            raise ValueError("El folio contiene caracteres no permitidos")

        return posixpath.join(self.BASE_PATH, folio)

    def build_file_path(self, folio: str, nombre_archivo: str) -> str:
        nombre_archivo = (nombre_archivo or "").strip()
        if not nombre_archivo:
            raise ValueError("El nombre del archivo es requerido")

        if ".." in nombre_archivo or "/" in nombre_archivo or "\\" in nombre_archivo:
            raise ValueError("El nombre del archivo contiene caracteres no permitidos")

        folio_path = self.build_folio_path(folio)
        return posixpath.join(folio_path, nombre_archivo)

    def list_files(self, folio: str):
        sftp = self.connect()
        remote_path = self.build_folio_path(folio)

        archivos = []
        for entry in sftp.listdir_attr(remote_path):
            es_directorio = False
            try:
                import stat
                es_directorio = stat.S_ISDIR(entry.st_mode)
            except Exception:
                pass

            archivos.append({
                "nombre": entry.filename,
                "size": entry.st_size,
                "modificado": entry.st_mtime,
                "es_directorio": es_directorio,
                "ruta": f"{folio}/{entry.filename}"
            })

        return archivos

    def open_file(self, folio: str, nombre_archivo: str):
        sftp = self.connect()
        remote_file_path = self.build_file_path(folio, nombre_archivo)
        file_obj = sftp.open(remote_file_path, "rb")
        return file_obj