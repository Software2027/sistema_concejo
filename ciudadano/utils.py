# ciudadano/utils.py
import os
import re
import unicodedata


def normalizar_nombre_archivo(nombre: str) -> str:
    """
    Normaliza el nombre de un archivo:
      - Convierte caracteres Unicode a ASCII (á→a, ñ→n, etc.)
      - Todo en minúsculas
      - Espacios y guiones → '_'
      - Elimina caracteres que no sean letra, número o '_'
      - Colapsa '_' múltiples en uno solo
      - Preserva la extensión original en minúsculas

    Ejemplos:
      'Acta Sesión Nº3 (2026).pdf'  →  'acta_sesion_n_3_2026.pdf'
      'Foto Concejal García.JPG'    →  'foto_concejal_garcia.jpg'
      'orden del día 045-2026.pdf'  →  'orden_del_dia_045_2026.pdf'
    """
    nombre_base, extension = os.path.splitext(nombre)
    extension = extension.lower()

    nombre_base = unicodedata.normalize('NFKD', nombre_base)
    nombre_base = nombre_base.encode('ascii', 'ignore').decode('ascii')
    nombre_base = nombre_base.lower()
    nombre_base = re.sub(r'[\s\-]+', '_', nombre_base)
    nombre_base = re.sub(r'[^\w]', '_', nombre_base)
    nombre_base = re.sub(r'_+', '_', nombre_base)
    nombre_base = nombre_base.strip('_')

    if not nombre_base:
        nombre_base = 'archivo'

    return f'{nombre_base}{extension}'


def eliminar_archivo_fisico(campo_archivo):
    """Elimina el archivo físico asociado a un FileField/ImageField si existe en disco."""
    if campo_archivo and campo_archivo.name:
        try:
            ruta = campo_archivo.path
            if os.path.isfile(ruta):
                os.remove(ruta)
        except Exception:
            pass


def audiencia_archivo_upload_path(instance, filename):
    """
    Genera la ruta de subida normalizada para un archivo adjunto de AudienciaPublica.
    Estructura: audiencias/{audiencia_id}/{nombre_normalizado}
    """
    nombre_limpio = normalizar_nombre_archivo(filename)
    return os.path.join('audiencias', str(instance.audiencia_id), nombre_limpio)


class UploadToNormalizado:
    """
    Callable serializable por Django Migrations.
    Reemplaza el patrón factory-con-closure que no puede ser serializado.

    Uso en models.py:
        from .utils import UploadToNormalizado

        foto       = models.ImageField(upload_to=UploadToNormalizado('concejales'))
        imagen     = models.ImageField(upload_to=UploadToNormalizado('noticias'))
        archivo    = models.FileField(upload_to=UploadToNormalizado('ordenes_pdf'))
        sesion_pdf = models.FileField(upload_to=UploadToNormalizado('sesion'))
    """

    def __init__(self, carpeta: str):
        self.carpeta = carpeta

    def __call__(self, instance, filename):
        nombre_limpio = normalizar_nombre_archivo(filename)
        return os.path.join(self.carpeta, nombre_limpio)

    def deconstruct(self):
        """Permite que Django serialice esta clase en las migraciones."""
        return (
            f'{self.__class__.__module__}.{self.__class__.__name__}',
            [self.carpeta],
            {},
        )