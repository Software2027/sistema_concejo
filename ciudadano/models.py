# ciudadano/models.py
import os
from django.db import models
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.files.uploadedfile import UploadedFile
from django.db.models.signals import post_delete
from django.dispatch import receiver
from .utils import (
    UploadToNormalizado,
    audiencia_archivo_upload_path,
    eliminar_archivo_fisico,
    normalizar_nombre_archivo,
)
import shutil
from django.conf import settings


def _eliminar_archivo(campo_archivo):
    """Elimina el archivo físico de un FileField/ImageField si existe."""
    eliminar_archivo_fisico(campo_archivo)


def _limpiar_texto(texto: str) -> str:
    """
    Elimina caracteres Unicode invisibles o problemáticos que MySQL utf8mb3
    no puede almacenar: espacios de ancho cero, separadores, emojis, etc.
    Conserva letras, números, puntuación y saltos de línea normales.
    """
    import unicodedata
    if not texto:
        return texto
    # Eliminar caracteres de la categoría 'Cf' (formato invisible) y
    # cualquier caracter fuera del plano básico (> U+FFFF) que rompe utf8mb3
    resultado = ''.join(
        c for c in texto
        if unicodedata.category(c) != 'Cf' and ord(c) <= 0xFFFF
    )
    return resultado

 
# =====================================================
# CONCEJAL
# =====================================================
class Concejal(models.Model):
    CARGO_CHOICES = [
        ('presidenta',               'PRESIDENTA'),
        ('vicepresidente_1',         'VICEPRESIDENTE I'),
        ('vicepresidente_2',         'VICEPRESIDENTE II'),
        ('secretaria_parlamentaria', 'SECRETARIA PARLAMENTARIA'),
        ('concejal',                 'CONCEJAL'),
        ('asesora_legal',            'ASESORA LEGAL'),  
    ]

    nombre    = models.CharField('Nombre', max_length=100)
    apellido  = models.CharField('Apellido', max_length=100)
    partido   = models.CharField('Partido / Bloque', max_length=150)
    cargo     = models.CharField('Cargo', max_length=30, choices=CARGO_CHOICES, default='concejal')
    orden     = models.PositiveSmallIntegerField('Orden de visualización', default=99)
    foto      = models.ImageField('Foto', upload_to=UploadToNormalizado('concejales'), blank=True, null=True)
    email     = models.EmailField('Email', blank=True)
    telefono  = models.CharField('Teléfono', max_length=30, blank=True)
    activo    = models.BooleanField('Activo', default=True)

    fecha_nacimiento   = models.DateField('Fecha de nacimiento', null=True, blank=True)
    lugar_nacimiento   = models.CharField('Lugar de nacimiento', max_length=200, blank=True)
    año_inicio_gestion = models.PositiveIntegerField('Año de inicio', null=True, blank=True,
                                                     validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    año_fin_gestion    = models.PositiveIntegerField('Año de fin', null=True, blank=True,
                                                     validators=[MinValueValidator(1900), MaxValueValidator(2100)])

    formacion_academica = models.TextField('Formación académica', blank=True)
    funcion_publica     = models.TextField('Función pública', blank=True)
    funcion_privada     = models.TextField('Función privada', blank=True)
    otras               = models.TextField('Otras actividades', blank=True)

    class Meta:
        db_table            = 'concejal'
        verbose_name        = 'Concejal'
        verbose_name_plural = 'Concejales'
        ordering            = ['orden', 'apellido']

    def __str__(self):
        return f'{self.apellido}, {self.nombre}'

    def get_nombre_completo(self):
        return f'{self.nombre} {self.apellido}'

    def get_periodo_gestion(self):
        if self.año_inicio_gestion and self.año_fin_gestion:
            return f"{self.año_inicio_gestion}/{self.año_fin_gestion}"
        return "No especificado"

    def get_edad(self):
        if self.fecha_nacimiento:
            from datetime import date
            hoy = date.today()
            edad = hoy.year - self.fecha_nacimiento.year
            if hoy.month < self.fecha_nacimiento.month or \
               (hoy.month == self.fecha_nacimiento.month and hoy.day < self.fecha_nacimiento.day):
                edad -= 1
            return edad
        return None

    def save(self, *args, **kwargs):
        # Limpiar caracteres invisibles/problemáticos de los campos de texto
        for campo in ('formacion_academica', 'funcion_publica', 'funcion_privada', 'otras',
                      'lugar_nacimiento', 'partido', 'nombre', 'apellido', 'email', 'telefono'):
            valor = getattr(self, campo, '')
            if valor:
                setattr(self, campo, _limpiar_texto(valor))
        # Eliminar foto anterior si se reemplaza
        if self.pk:
            try:
                anterior = Concejal.objects.get(pk=self.pk)
                if anterior.foto and anterior.foto != self.foto:
                    _eliminar_archivo(anterior.foto)
            except Concejal.DoesNotExist:
                pass
        super().save(*args, **kwargs)


# =====================================================
# NOTICIA
# =====================================================
class Noticia(models.Model):
    ESTADO_BORRADOR  = 'borrador'
    ESTADO_PUBLICADA = 'publicada'

    ESTADO_CHOICES = [
        (ESTADO_BORRADOR,  'Borrador'),
        (ESTADO_PUBLICADA, 'Publicada'),
    ]

    titulo            = models.CharField('Título', max_length=250)
    slug              = models.SlugField('Slug', max_length=250, unique=True, blank=True)
    contenido         = models.TextField('Contenido')
    imagen            = models.ImageField('Imagen destacada', upload_to=UploadToNormalizado('noticias'), blank=True, null=True)
    fecha_publicacion = models.DateTimeField('Fecha de publicación', auto_now_add=True)

    estado = models.CharField(
        'Estado',
        max_length=20,
        choices=ESTADO_CHOICES,
        default=ESTADO_BORRADOR,
    )

    creado_por = models.ForeignKey(
        'panel.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='noticias_creadas',
        verbose_name='Creado por',
    )

    class Meta:
        db_table            = 'noticia'
        verbose_name        = 'Noticia'
        verbose_name_plural = 'Noticias'
        ordering            = ['-fecha_publicacion']

    def __str__(self):
        return self.titulo

    @property
    def activo(self):
        return self.estado == self.ESTADO_PUBLICADA

    def esta_publicada(self):
        return self.estado == self.ESTADO_PUBLICADA

    def save(self, *args, **kwargs):
        # Eliminar imagen anterior si se reemplaza
        if self.pk:
            try:
                anterior = Noticia.objects.get(pk=self.pk)
                if anterior.imagen and anterior.imagen != self.imagen:
                    _eliminar_archivo(anterior.imagen)
            except Noticia.DoesNotExist:
                pass
        # Generar slug único
        if not self.slug:
            base_slug = slugify(self.titulo)
            slug = base_slug
            n = 1
            while Noticia.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{n}'
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


# =====================================================
# ORDEN DEL DÍA
# =====================================================
class OrdenDia(models.Model):
    ESTADO_PENDIENTE = 'pendiente'
    ESTADO_PUBLICADA = 'publicada'

    ESTADO_CHOICES = [
        (ESTADO_PENDIENTE, 'Pendiente de aprobación'),
        (ESTADO_PUBLICADA, 'Publicada'),
    ]

    numero        = models.CharField('Número de orden', max_length=20, help_text='Ej: 045/2026')
    fecha         = models.DateField('Fecha de sesión')
    titulo        = models.CharField('Título / Descripción', max_length=300)
    archivo_pdf   = models.FileField('Archivo PDF', upload_to=UploadToNormalizado('ordenes_pdf'), blank=True, null=True)
    observaciones = models.TextField('Observaciones internas', blank=True)
    fecha_carga   = models.DateTimeField('Fecha de carga', auto_now_add=True)

    estado = models.CharField(
        'Estado',
        max_length=20,
        choices=ESTADO_CHOICES,
        default=ESTADO_PENDIENTE,
    )

    creado_por = models.ForeignKey(
        'panel.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ordenes_creadas',
        verbose_name='Creado por',
    )

    class Meta:
        db_table            = 'orden_dia'
        verbose_name        = 'Orden del Día'
        verbose_name_plural = 'Órdenes del Día'
        ordering            = ['-fecha', '-numero']

    def __str__(self):
        return f'Orden {self.numero} — {self.fecha}'

    @property
    def publicada(self):
        return self.estado == self.ESTADO_PUBLICADA

    def esta_publicada(self):
        return self.estado == self.ESTADO_PUBLICADA

    def esta_pendiente(self):
        return self.estado == self.ESTADO_PENDIENTE

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                anterior = OrdenDia.objects.get(pk=self.pk)
                if anterior.archivo_pdf and anterior.archivo_pdf != self.archivo_pdf:
                    _eliminar_archivo(anterior.archivo_pdf)
            except OrdenDia.DoesNotExist:
                pass
        super().save(*args, **kwargs)


# =====================================================
# SESIÓN
# =====================================================
class Sesion(models.Model):

    titulo      = models.CharField('Título', max_length=200)
    fecha       = models.DateTimeField('Fecha y hora de sesión')
    lugar       = models.CharField('Lugar', max_length=200, blank=True,
                                   help_text='Ej: Sala de Sesiones del HCD')
    sesion_pdf  = models.FileField('Acta / PDF de sesión', upload_to=UploadToNormalizado('sesion'), blank=True, null=True)
    descripcion = models.TextField('Descripción / Temario', blank=True)
    activa      = models.BooleanField('Visible en el sitio', default=True)
    fecha_carga = models.DateTimeField('Fecha de carga', auto_now_add=True)

    creado_por = models.ForeignKey(
        'panel.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sesiones_creadas',
        verbose_name='Creado por',
    )

    class Meta:
        db_table            = 'sesion'
        verbose_name        = 'Sesión'
        verbose_name_plural = 'Sesiones'
        ordering            = ['fecha']

    def __str__(self):
        return f'{self.titulo} ({self.fecha:%d/%m/%Y %H:%M})'

    def es_proxima(self):
        from django.utils import timezone
        return self.fecha >= timezone.now()

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                anterior = Sesion.objects.get(pk=self.pk)
                if anterior.sesion_pdf and anterior.sesion_pdf != self.sesion_pdf:
                    _eliminar_archivo(anterior.sesion_pdf)
            except Sesion.DoesNotExist:
                pass
        super().save(*args, **kwargs)


# =====================================================
# MENSAJE DE CONTACTO
# =====================================================
class MensajeContacto(models.Model):
    nombre   = models.CharField(max_length=100)
    email    = models.EmailField()
    telefono = models.CharField(max_length=20, blank=True, null=True)
    asunto   = models.CharField(max_length=200)
    mensaje  = models.TextField()
    fecha    = models.DateTimeField(auto_now_add=True)
    leido    = models.BooleanField(default=False)

    class Meta:
        verbose_name        = "Mensaje de contacto"
        verbose_name_plural = "Mensajes de contacto"
        ordering            = ['-fecha']

    def __str__(self):
        return f"{self.asunto} - {self.nombre} ({self.fecha.strftime('%d/%m/%Y')})"


# =====================================================
# CONTADOR DE VISITAS
# =====================================================
class VisitaContador(models.Model):
    """Modelo para contar visitas del sitio"""
    total_visitas = models.BigIntegerField(default=0, help_text="Total de visitas del sitio")
    visitas_hoy = models.IntegerField(default=0, help_text="Visitas del día actual")
    ultima_actualizacion = models.DateField(auto_now=True, help_text="Última fecha de actualización")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'visita_contador'
        verbose_name = "Contador de Visitas"
        verbose_name_plural = "Contadores de Visitas"
    
    def __str__(self):
        return f"Total visitas: {self.total_visitas}"
    
    @classmethod
    def obtener_contador(cls):
        """Obtiene o crea el contador único"""
        contador, created = cls.objects.get_or_create(id=1)
        return contador
    
    @classmethod
    def registrar_visita(cls):
        """Registra UNA visita por cada carga de página, sin filtros"""
        contador = cls.obtener_contador()
        
        from django.utils import timezone
        hoy = timezone.now().date()
        
        # Verificar si es un nuevo día para resetear visitas_hoy
        if contador.ultima_actualizacion != hoy:
            contador.visitas_hoy = 0
        
        # Incrementar contadores (sin importar quién o cuándo)
        contador.total_visitas += 1
        contador.visitas_hoy += 1
        contador.save()
        
        return contador


# =====================================================
# AUDIENCIA PÚBLICA
# =====================================================

def audiencia_upload_path(instance, filename):
    """
    Genera la ruta de subida para los archivos de una audiencia.
    Estructura: audiencias/{id}/{nombre_normalizado_del_archivo}
    
    Ejemplo: audiencias/1/acta_audiencia_2026.pdf
    """
    # Normalizar el nombre del archivo
    nombre_limpio = normalizar_nombre_archivo(filename)
    
    # Retornar la ruta completa: audiencias/id/nombre_del_archivo
    return os.path.join('audiencias', str(instance.pk), nombre_limpio)


class AudienciaPublica(models.Model):
    ESTADO_BORRADOR = 'borrador'
    ESTADO_PUBLICADA = 'publicada'
    ESTADO_CANCELADA = 'cancelada'

    ESTADO_CHOICES = [
        (ESTADO_BORRADOR, 'Borrador'),
        (ESTADO_PUBLICADA, 'Publicada'),
        (ESTADO_CANCELADA, 'Cancelada'),
    ]

    titulo = models.CharField('Título', max_length=250)
    descripcion = models.TextField('Descripción')
    fecha = models.DateField('Fecha')
    hora = models.TimeField('Hora')
    lugar = models.CharField('Lugar', max_length=300)
    normativa_antecedentes = models.TextField('Normativa y antecedentes', blank=True)
    formulario_inscripcion = models.TextField('Formulario de inscripción', blank=True, help_text='Texto informativo sobre cómo inscribirse a la audiencia. Se mostrará en el banner de inscripción.')
    link_formulario = models.URLField('Link del formulario de inscripción', max_length=500, blank=True, null=True, help_text='URL del formulario de inscripción (Google Forms, etc.). Si se completa, se mostrará un botón de acceso directo.')
    
    # Imagen destacada con upload personalizado (documentos adjuntos en AudienciaArchivo)
    imagen = models.ImageField(
        'Imagen',
        upload_to=audiencia_upload_path,
        blank=True,
        null=True,
    )

    estado = models.CharField(
        'Estado',
        max_length=20,
        choices=ESTADO_CHOICES,
        default=ESTADO_BORRADOR,
    )

    fecha_carga = models.DateTimeField('Fecha de carga', auto_now_add=True)
    fecha_actualizacion = models.DateTimeField('Fecha de actualización', auto_now=True)

    creado_por = models.ForeignKey(
        'panel.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audiencias_creadas',
        verbose_name='Creado por',
    )

    class Meta:
        db_table = 'audiencia_publica'
        verbose_name = 'Audiencia Pública'
        verbose_name_plural = 'Audiencias Públicas'
        ordering = ['-fecha', '-hora']

    def __str__(self):
        return f'{self.titulo} - {self.fecha}'

    @property
    def esta_publicada(self):
        return self.estado == self.ESTADO_PUBLICADA

    @property
    def esta_cancelada(self):
        return self.estado == self.ESTADO_CANCELADA

    def get_carpeta_audiencia(self):
        """Retorna el nombre de la carpeta de esta audiencia"""
        return str(self.pk)

    def get_ruta_carpeta_completa(self):
        """Retorna la ruta completa en el sistema de archivos de la carpeta de la audiencia"""
        return os.path.join(settings.MEDIA_ROOT, 'audiencias', str(self.pk))

    def save(self, *args, **kwargs):
        # Limpiar caracteres invisibles/problemáticos
        for campo in ('titulo', 'descripcion', 'lugar', 'normativa_antecedentes', 'formulario_inscripcion'):
            valor = getattr(self, campo, '')
            if valor:
                setattr(self, campo, _limpiar_texto(valor))

        # Verificar si es una nueva instancia (sin ID)
        es_nuevo = self.pk is None

        if es_nuevo:
            imagen_temp = self.imagen
            if imagen_temp:
                # Guardar primero sin imagen para obtener el ID de carpeta
                self.imagen = None
                super().save(*args, **kwargs)
                self.imagen = imagen_temp
                super().save(update_fields=['imagen'])
                return
            super().save(*args, **kwargs)
            return

        # Para edición: eliminar imagen anterior si se reemplaza o se limpia
        try:
            anterior = AudienciaPublica.objects.get(pk=self.pk)
            if anterior.imagen:
                es_nueva_imagen = isinstance(getattr(self.imagen, '_file', None), UploadedFile)
                cambio_imagen = anterior.imagen.name != (self.imagen.name if self.imagen else '')
                if es_nueva_imagen or cambio_imagen:
                    _eliminar_archivo(anterior.imagen)
        except AudienciaPublica.DoesNotExist:
            pass

        super().save(*args, **kwargs)


class AudienciaArchivo(models.Model):
    """
    Archivos adjuntos asociados a una AudienciaPublica (máximo 6 por audiencia).
    Se guardan en media/audiencias/{audiencia_id}/{nombre_normalizado}.
    """
    MAX_ARCHIVOS_POR_AUDIENCIA = 6

    audiencia = models.ForeignKey(
        AudienciaPublica,
        on_delete=models.CASCADE,
        related_name='archivos',
        verbose_name='Audiencia pública',
    )
    titulo = models.CharField(
        'Nombre descriptivo',
        max_length=150,
        blank=True,
        help_text='Opcional. Si se deja vacío se mostrará el nombre del archivo.',
    )
    archivo = models.FileField(
        'Archivo',
        upload_to=audiencia_archivo_upload_path,
    )
    orden = models.PositiveSmallIntegerField('Orden', default=0)
    fecha_carga = models.DateTimeField('Fecha de carga', auto_now_add=True)

    class Meta:
        db_table = 'audiencia_archivo'
        verbose_name = 'Archivo de Audiencia'
        verbose_name_plural = 'Archivos de Audiencia'
        ordering = ['orden', 'id']

    def __str__(self):
        return f'{self.etiqueta_publica} ({self.audiencia})'

    @property
    def nombre_archivo(self):
        if self.archivo and self.archivo.name:
            return os.path.basename(self.archivo.name)
        return ''

    @property
    def etiqueta_publica(self):
        if self.titulo and self.titulo.strip():
            return self.titulo.strip()
        return self.nombre_archivo or 'Documento adjunto'

    @property
    def extension(self):
        if self.archivo and self.archivo.name:
            return os.path.splitext(self.archivo.name)[1].lower()
        return ''

    @property
    def icono_fa(self):
        ext = self.extension
        if ext == '.pdf':
            return 'fas fa-file-pdf'
        if ext in ('.doc', '.docx'):
            return 'fas fa-file-word'
        if ext in ('.xls', '.xlsx', '.csv'):
            return 'fas fa-file-excel'
        if ext in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
            return 'fas fa-file-image'
        return 'fas fa-file-alt'

    @property
    def tamano_seguro(self):
        try:
            if self.archivo and self.archivo.name and os.path.isfile(self.archivo.path):
                return self.archivo.size
        except Exception:
            pass
        return None

    def save(self, *args, **kwargs):
        if self.titulo:
            self.titulo = _limpiar_texto(self.titulo)

        # Al reemplazar un archivo existente, eliminar el archivo físico anterior
        if self.pk:
            anterior = AudienciaArchivo.objects.filter(pk=self.pk).first()
            if anterior and anterior.archivo:
                es_nuevo_archivo = isinstance(getattr(self.archivo, '_file', None), UploadedFile)
                cambio_nombre = anterior.archivo.name != (self.archivo.name if self.archivo else '')
                if es_nuevo_archivo or cambio_nombre:
                    _eliminar_archivo(anterior.archivo)

        super().save(*args, **kwargs)


# =====================================================
# SEÑALES — eliminar archivos al borrar el registro
# =====================================================

@receiver(post_delete, sender=Concejal)
def concejal_post_delete(sender, instance, **kwargs):
    _eliminar_archivo(instance.foto)


@receiver(post_delete, sender=Noticia)
def noticia_post_delete(sender, instance, **kwargs):
    _eliminar_archivo(instance.imagen)


@receiver(post_delete, sender=OrdenDia)
def orden_dia_post_delete(sender, instance, **kwargs):
    _eliminar_archivo(instance.archivo_pdf)


@receiver(post_delete, sender=Sesion)
def sesion_post_delete(sender, instance, **kwargs):
    _eliminar_archivo(instance.sesion_pdf)
    
@receiver(post_delete, sender=AudienciaArchivo)
def audiencia_archivo_post_delete(sender, instance, **kwargs):
    """Elimina físicamente el archivo adjunto cuando se borra el registro."""
    _eliminar_archivo(instance.archivo)


@receiver(post_delete, sender=AudienciaPublica)
def audiencia_post_delete(sender, instance, **kwargs):
    """
    Elimina la carpeta completa de la audiencia cuando se borra el registro.
    """
    carpeta_audiencia = instance.get_ruta_carpeta_completa()

    if os.path.exists(carpeta_audiencia):
        try:
            # Eliminar la carpeta completa con todos sus archivos
            shutil.rmtree(carpeta_audiencia)
        except Exception:
            if instance.imagen:
                _eliminar_archivo(instance.imagen)

            # Intentar eliminar la carpeta vacía
            try:
                if os.path.exists(carpeta_audiencia):
                    os.rmdir(carpeta_audiencia)
            except Exception:
                pass
