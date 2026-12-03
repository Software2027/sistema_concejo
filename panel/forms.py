from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.db.models import Q
from django.contrib.auth.hashers import make_password
from ciudadano.models import *
from .models import *


# ── Concejal (admin: crear/editar ficha pública + vincular usuario) ───────────

class ConcejalForm(forms.ModelForm):
    """
    Formulario para que el admin cree o edite una ficha pública de Concejal.
    Incluye un dropdown para vincular un Usuario (rol concejal o secretaria).
    """
    usuario_vinculado = forms.ModelChoiceField(
        queryset=Usuario.objects.filter(
            role__in=('concejal', 'secretaria'),
            is_active=True,
        ).filter(
            # Solo usuarios sin ficha aún, o el mismo que ya está vinculado
            concejal__isnull=True,
        ),
        required=False, 
        label='Usuario del panel vinculado',
        help_text='Seleccioná el usuario (concejal o secretaría) que gestionará esta ficha.',
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label='— Sin usuario vinculado —',
    )

    class Meta:
        model = Concejal
        fields = [
            'nombre', 'apellido', 'partido', 'cargo', 'orden',
            'fecha_nacimiento', 'lugar_nacimiento',
            'año_inicio_gestion', 'año_fin_gestion',
            'email', 'telefono', 'foto', 'activo',
            'formacion_academica', 'funcion_publica', 'funcion_privada', 'otras',
        ]
        labels = {
            'nombre':               'Nombre',
            'apellido':             'Apellido',
            'partido':              'Partido político / Bloque',
            'cargo':                'Cargo',
            'orden':                'Orden de visualización',
            'fecha_nacimiento':     'Fecha de nacimiento',
            'lugar_nacimiento':     'Lugar de nacimiento',
            'año_inicio_gestion':   'Año de inicio',
            'año_fin_gestion':      'Año de fin',
            'email':                'Correo electrónico',
            'telefono':             'Teléfono',
            'foto':                 'Fotografía',
            'activo':               '¿Está activo?',
            'formacion_academica':  'Formación académica',
            'funcion_publica':      'Función pública',
            'funcion_privada':      'Función privada',
            'otras':                'Otras actividades',
        }
        help_texts = {
            'foto':               'La imagen se mostrará en la página pública.',
            'año_inicio_gestion': 'Año de inicio de la gestión (ej: 2023)',
            'año_fin_gestion':    'Año de fin de la gestión (ej: 2027)',
            'fecha_nacimiento':   'Fecha de nacimiento del concejal.',
            'lugar_nacimiento':   'Ciudad y provincia de nacimiento.',
            'orden':              'Número de orden para la visualización en la página (menor = primero).',
        }
        widgets = {
            'foto':               forms.FileInput(attrs={'accept': 'image/*'}),
            'fecha_nacimiento':   forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control fecha-input', 'placeholder': 'dd/mm/aaaa'},
                format='%Y-%m-%d'
            ),
            'año_inicio_gestion': forms.NumberInput(attrs={'min': '1900', 'max': '2100', 'placeholder': '2023'}),
            'año_fin_gestion':    forms.NumberInput(attrs={'min': '1900', 'max': '2100', 'placeholder': '2027'}),
            'lugar_nacimiento':   forms.TextInput(attrs={'placeholder': 'Ej: Córdoba, Capital'}),
            'formacion_academica': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ej: Abogado - UNC (2005)'}),
            'funcion_publica':    forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ej: Concejal desde 2019...'}),
            'funcion_privada':    forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ej: Docente universitario...'}),
            'otras':              forms.Textarea(attrs={'rows': 4, 'placeholder': 'Otras actividades relevantes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.fecha_nacimiento:
            self.initial['fecha_nacimiento'] = self.instance.fecha_nacimiento.strftime('%Y-%m-%d')

        # En edición: incluir en el queryset al usuario que ya está vinculado,
        # aunque ese usuario ya tenga concejal_id (porque es el propio).
        if self.instance and self.instance.pk:
            try:
                usuario_actual = self.instance.usuario  # related_name='usuario'
                self.initial['usuario_vinculado'] = usuario_actual.pk
                # Ampliar el queryset para incluir al usuario ya vinculado
                self.fields['usuario_vinculado'].queryset = Usuario.objects.filter(
                    role__in=('concejal', 'secretaria'),
                    is_active=True,
                ).filter(
                    Q(concejal__isnull=True) | Q(pk=usuario_actual.pk)
                )
            except Usuario.DoesNotExist:
                pass

    def clean(self): 
        cleaned_data = super().clean()
        año_inicio = cleaned_data.get('año_inicio_gestion')
        año_fin    = cleaned_data.get('año_fin_gestion')
        if (año_inicio and not año_fin) or (not año_inicio and año_fin):
            raise forms.ValidationError(
                "Debés completar tanto el año de inicio como el año de fin, o dejar ambos vacíos."
            )
        if año_inicio and año_fin and año_fin < año_inicio:
            raise forms.ValidationError("El año de fin no puede ser menor al año de inicio.")
        return cleaned_data

    def save(self, commit=True):
        concejal = super().save(commit=commit)

        if commit:
            usuario_nuevo = self.cleaned_data.get('usuario_vinculado')

            # Desvincular usuario anterior si cambió
            try:
                usuario_anterior = concejal.usuario
                if usuario_anterior and usuario_anterior != usuario_nuevo:
                    usuario_anterior.concejal = None
                    usuario_anterior.save(update_fields=['concejal'])
            except Usuario.DoesNotExist:
                pass

            # Vincular nuevo usuario
            if usuario_nuevo:
                usuario_nuevo.concejal = concejal
                usuario_nuevo.save(update_fields=['concejal'])

        return concejal


# ── Noticias ──────────────────────────────────────────────────────────────────

class NoticiaForm(forms.ModelForm):
    class Meta:
        model = Noticia
        fields = ['titulo', 'contenido', 'imagen', 'estado']
        labels = {
            'titulo':    'Título',
            'contenido': 'Contenido',
            'imagen':    'Imagen destacada',
            'estado':    'Estado de publicación',
        }
        help_texts = {
            'imagen':    'Imagen principal que se mostrará en el listado y detalle de la noticia.',
            'contenido': 'Podés usar saltos de línea para separar párrafos.',
            'titulo':    'Título claro y descriptivo de la noticia.',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Ej: El Concejo aprobó el presupuesto 2026',
                'autofocus': True,
                'class': 'form-control',
            }),
            'contenido': forms.Textarea(attrs={
                'rows': 12,
                'placeholder': 'Escribí el contenido completo de la noticia...',
                'class': 'form-control',
            }),
            'imagen': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'form-control',
            }),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        if usuario and usuario.role == 'secretaria':
            self.fields['estado'].widget = forms.HiddenInput()
            self.fields['estado'].initial = Noticia.ESTADO_BORRADOR

    def clean_estado(self):
        estado = self.cleaned_data.get('estado')
        if getattr(self, '_usuario_role', None) == 'secretaria':
            return Noticia.ESTADO_BORRADOR
        return estado


# ── Órdenes del Día ───────────────────────────────────────────────────────────

class OrdenDiaForm(forms.ModelForm):
    class Meta:
        model = OrdenDia
        fields = ['numero', 'fecha', 'titulo', 'archivo_pdf', 'estado', 'observaciones']
        labels = {
            'numero':        'Número de orden',
            'fecha':         'Fecha de sesión',
            'titulo':        'Título / Descripción',
            'archivo_pdf':   'Archivo PDF',
            'estado':        'Estado de publicación',
            'observaciones': 'Observaciones internas',
        }
        help_texts = {
            'numero':        'Formato: NNN/AAAA (ej: 045/2026)',
            'fecha':         'Fecha en que se realizó la sesión.',
            'archivo_pdf':   'Solo archivos PDF. Tamaño máximo recomendado: 10 MB.',
            'observaciones': 'Notas internas. No se muestran en el sitio público.',
            'titulo':        'Descripción breve del contenido de la orden.',
        }
        widgets = {
            'numero': forms.TextInput(attrs={'placeholder': 'Ej: 045/2026', 'autofocus': True}),
            'fecha': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control fecha-input'},
                format='%Y-%m-%d',
            ),
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Ej: Sesión ordinaria — aprobación de ordenanzas',
            }),
            'archivo_pdf':   forms.FileInput(attrs={'accept': 'application/pdf'}),
            'estado':        forms.Select(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Observaciones internas (opcional)...',
            }),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.fecha:
            self.initial['fecha'] = self.instance.fecha.strftime('%Y-%m-%d')
        if usuario and usuario.role == 'secretaria':
            self.fields['estado'].widget = forms.HiddenInput()
            self.fields['estado'].initial = OrdenDia.ESTADO_PENDIENTE

    def clean_estado(self):
        estado = self.cleaned_data.get('estado')
        if getattr(self, '_usuario_role', None) == 'secretaria':
            return OrdenDia.ESTADO_PENDIENTE
        return estado

    def clean_archivo_pdf(self):
        archivo = self.cleaned_data.get('archivo_pdf')
        if archivo and hasattr(archivo, 'content_type'):
            if archivo.content_type != 'application/pdf':
                raise forms.ValidationError("Solo se permiten archivos PDF.")
            if archivo.size > 15 * 1024 * 1024:
                raise forms.ValidationError("El archivo no puede superar los 15 MB.")
        return archivo

    def clean_numero(self):
        numero = self.cleaned_data.get('numero', '').strip()
        if numero and '/' not in numero:
            raise forms.ValidationError("El formato debe ser NNN/AAAA (ej: 045/2026).")
        return numero


# ── Mi Perfil: edición de ficha pública (concejal y secretaría) ──────────────

class MiPerfilForm(forms.ModelForm):
    """
    Permite a concejales y secretaría editar su propia ficha pública en ciudadano.Concejal.
    Los campos institucionales (cargo, partido, activo, orden, período) son de solo lectura:
    solo el admin puede modificarlos desde la vista de Concejales.
    """
    class Meta:
        model = Concejal
        fields = [
            'nombre', 'apellido',
            'fecha_nacimiento', 'lugar_nacimiento',
            'email', 'telefono', 'foto',
            'formacion_academica', 'funcion_publica', 'funcion_privada', 'otras',
        ]
        labels = {
            'nombre':              'Nombre',
            'apellido':            'Apellido',
            'fecha_nacimiento':    'Fecha de nacimiento',
            'lugar_nacimiento':    'Lugar de nacimiento',
            'email':               'Correo electrónico público',
            'telefono':            'Teléfono',
            'foto':                'Fotografía',
            'formacion_academica': 'Formación académica',
            'funcion_publica':     'Función pública',
            'funcion_privada':     'Función privada',
            'otras':               'Otras actividades',
        }
        help_texts = {
            'foto':             'La imagen se mostrará en la página pública.',
            'email':            'Este email aparece en la página pública, no es el de acceso al panel.',
            'fecha_nacimiento': 'Fecha de nacimiento.',
            'lugar_nacimiento': 'Ciudad y provincia de nacimiento.',
        }
        widgets = {
            'foto': forms.FileInput(attrs={'accept': 'image/*', 'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'},
                format='%Y-%m-%d',
            ),
            'nombre':              forms.TextInput(attrs={'class': 'form-control'}),
            'apellido':            forms.TextInput(attrs={'class': 'form-control'}),
            'lugar_nacimiento':    forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Córdoba, Capital'}),
            'email':               forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}),
            'telefono':            forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 351 123-4567'}),
            'formacion_academica': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'funcion_publica':     forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'funcion_privada':     forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'otras':               forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.fecha_nacimiento:
            self.initial['fecha_nacimiento'] = self.instance.fecha_nacimiento.strftime('%Y-%m-%d')
                  
 
class SesionForm(forms.ModelForm):
    fecha = forms.DateTimeField(
        label='Fecha y hora',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M'],
    )

    class Meta:
        model = Sesion
        fields = ['titulo', 'fecha', 'lugar', 'sesion_pdf', 'descripcion', 'activa']
        labels = {
            'titulo': 'Título',
            'fecha': 'Fecha y hora',
            'lugar': 'Lugar',
            'sesion_pdf': 'Acta / PDF de sesión',
            'descripcion': 'Descripción / Temario',
            'activa': 'Visible en el sitio',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 4}),
            'sesion_pdf': forms.FileInput(attrs={'accept': 'application/pdf'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar el campo PDF
        if self.instance and self.instance.pk and self.instance.sesion_pdf:
            # Si es edición y tiene archivo, no requerido y sin checkbox de limpiar
            self.fields['sesion_pdf'].required = False
            self.fields['sesion_pdf'].widget.attrs.pop('clear_checkbox_label', None)
            self.fields['sesion_pdf'].help_text = 'Dejá vacío para mantener el PDF actual. Seleccioná un archivo para reemplazarlo.'
            
            # IMPORTANTE: Deshabilitar el checkbox de "limpiar" que Django agrega automáticamente
            self.fields['sesion_pdf'].widget.clear_checkbox = False
        else:
            # Si es creación, el PDF es requerido
            self.fields['sesion_pdf'].required = True
            self.fields['sesion_pdf'].help_text = 'Subí el archivo PDF de la sesión.'
            
# ── Audiencias Públicas ──────────────────────────────────────────────────────────

class AudienciaPublicaForm(forms.ModelForm):
    fecha = forms.DateField(
        label='Fecha',
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'},
            format='%Y-%m-%d'
        ),
        input_formats=['%Y-%m-%d'],
    )
    hora = forms.TimeField(
        label='Hora',
        widget=forms.TimeInput(
            attrs={'type': 'time', 'class': 'form-control'},
            format='%H:%M'
        ),
        input_formats=['%H:%M'],
    )
    eliminar_imagen = forms.BooleanField(
        required=False,
        label='Eliminar imagen actual',
        widget=forms.CheckboxInput(attrs={'class': 'checkbox-eliminar-imagen'}),
    )

    class Meta:
        model = AudienciaPublica
        fields = [
            'titulo', 'descripcion', 'fecha', 'hora', 'lugar',
            'normativa_antecedentes', 'formulario_inscripcion', 'link_formulario', 'imagen', 'estado'
        ]
        labels = {
            'titulo': 'Título',
            'descripcion': 'Descripción',
            'fecha': 'Fecha',
            'hora': 'Hora',
            'lugar': 'Lugar',
            'normativa_antecedentes': 'Normativa y antecedentes',
            'formulario_inscripcion': 'Formulario de inscripción',
            'link_formulario': 'Link del formulario de inscripción',
            'imagen': 'Imagen',
            'estado': 'Estado de publicación',
        }
        help_texts = {
            'titulo': 'Título claro y descriptivo de la audiencia pública.',
            'descripcion': 'Descripción detallada de la audiencia.',
            'fecha': 'Fecha en que se realizará la audiencia.',
            'hora': 'Hora de inicio de la audiencia.',
            'lugar': 'Lugar donde se llevará a cabo la audiencia.',
            'normativa_antecedentes': 'Normativa que regula la audiencia y antecedentes relevantes.',
            'formulario_inscripcion': 'Texto o instrucciones para la inscripción. Se mostrará en un banner destacado.',
            'link_formulario': 'URL del formulario (ej: https://forms.gle/xxx). Se mostrará como botón "Inscribirse aquí".',
            'imagen': 'Imagen destacada para la audiencia - El nombre se normalizará automáticamente.',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Ej: Audiencia Pública por el Presupuesto 2026',
                'autofocus': True,
                'class': 'form-control',
            }),
            'descripcion': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Descripción detallada de la audiencia...',
                'class': 'form-control',
            }),
            'lugar': forms.TextInput(attrs={
                'placeholder': 'Ej: Sala de Sesiones del HCD',
                'class': 'form-control',
            }),
            'normativa_antecedentes': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Normativa y antecedentes...',
                'class': 'form-control',
            }),
            'formulario_inscripcion': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Ej: Para inscribirse, completar el formulario en...',
                'class': 'form-control',
            }),
            'link_formulario': forms.URLInput(attrs={
                'placeholder': 'https://forms.gle/Dhcy7Dap4GnEnU6C7',
                'class': 'form-control',
            }),
            'imagen': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'form-control form-control-file',
            }),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)

        # Configurar imagen en edición
        if self.instance and self.instance.pk:
            self.fields['imagen'].required = False
            if self.instance.imagen:
                self.fields['imagen'].help_text = 'Seleccioná una nueva imagen para reemplazar la actual (la anterior se eliminará del servidor).'

        # Si el usuario es secretaria, forzar estado a borrador
        if usuario and usuario.role == 'secretaria':
            self.fields['estado'].widget = forms.HiddenInput()
            self.fields['estado'].initial = AudienciaPublica.ESTADO_BORRADOR

    MAX_TAMANO_IMAGEN_MB = 10

    def clean_estado(self):
        estado = self.cleaned_data.get('estado')
        if getattr(self, '_usuario_role', None) == 'secretaria':
            return AudienciaPublica.ESTADO_BORRADOR
        return estado

    def clean_imagen(self):
        imagen = self.cleaned_data.get('imagen')
        if not imagen:
            return imagen

        # Solo validar si es un archivo nuevo (UploadedFile)
        if hasattr(imagen, 'content_type'):
            if not imagen.content_type.startswith('image/'):
                raise forms.ValidationError("El archivo debe ser una imagen.")
            if imagen.size > self.MAX_TAMANO_IMAGEN_MB * 1024 * 1024:
                raise forms.ValidationError(f"La imagen no puede superar los {self.MAX_TAMANO_IMAGEN_MB} MB.")
        return imagen


class AudienciaArchivoForm(forms.ModelForm):
    """Formulario individual para cada documento adjunto de una Audiencia Pública."""

    MAX_TAMANO_ARCHIVO_MB = 50

    class Meta:
        model = AudienciaArchivo
        fields = ['titulo', 'archivo']
        labels = {
            'titulo': 'Nombre descriptivo (opcional)',
            'archivo': 'Archivo',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Decreto de convocatoria, Anexo I (opcional)',
            }),
            'archivo': forms.FileInput(attrs={
                'class': 'form-control form-control-file archivo-adjunto-input',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.archivo:
            self.fields['archivo'].required = False

    def clean_archivo(self):
        archivo = self.cleaned_data.get('archivo')
        if not archivo:
            return archivo

        if hasattr(archivo, 'content_type'):
            if archivo.size > self.MAX_TAMANO_ARCHIVO_MB * 1024 * 1024:
                raise forms.ValidationError(f"El archivo no puede superar los {self.MAX_TAMANO_ARCHIVO_MB} MB.")
        return archivo


class BaseAudienciaArchivoFormSet(BaseInlineFormSet):
    """Formset con validación estricta del límite máximo de 6 archivos activos."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return

        activos = 0
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get('DELETE'):
                continue
            if form.cleaned_data.get('archivo') or (form.instance and form.instance.pk):
                activos += 1

        if activos > AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA:
            raise forms.ValidationError(
                f"Solo se permiten hasta {AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA} archivos adjuntos por audiencia."
            )


AudienciaArchivoFormSet = inlineformset_factory(
    AudienciaPublica,
    AudienciaArchivo,
    form=AudienciaArchivoForm,
    formset=BaseAudienciaArchivoFormSet,
    extra=0,
    max_num=AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA,
    validate_max=True,
    can_delete=True,
)