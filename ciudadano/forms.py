# ciudadano/forms.py
from django import forms
from .models import MensajeContacto


class ContactoForm(forms.ModelForm):
    """Formulario de contacto público."""

    class Meta:
        model = MensajeContacto
        fields = ['nombre', 'email', 'telefono', 'asunto', 'mensaje']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingresá tu nombre completo',
                'autocomplete': 'name',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'tu@email.com',
                'autocomplete': 'email',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '(03541) 40-0000',
                'autocomplete': 'tel',
            }),
            'asunto': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Asunto de tu mensaje',
            }),
            'mensaje': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Escribí tu consulta o comentario...',
                'rows': 6,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Personalizar labels
        self.fields['nombre'].label = 'Nombre completo'
        self.fields['email'].label = 'Correo electrónico'
        self.fields['telefono'].label = 'Teléfono'
        self.fields['asunto'].label = 'Asunto'
        self.fields['mensaje'].label = 'Mensaje'
        
        # Marcar teléfono como opcional
        self.fields['telefono'].required = False

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        if len(nombre) < 3:
            raise forms.ValidationError('El nombre debe tener al menos 3 caracteres.')
        if not any(c.isalpha() for c in nombre):
            raise forms.ValidationError('El nombre debe contener al menos una letra.')
        return nombre

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise forms.ValidationError('El email es obligatorio.')
        # El formato ya lo valida EmailField
        return email

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono', '').strip()
        if telefono:  # Solo validar si se ingresó algo
            # Eliminar caracteres no numéricos para validar
            numeros = ''.join(filter(str.isdigit, telefono))
            if len(numeros) < 8:
                raise forms.ValidationError('El teléfono debe tener al menos 8 dígitos.')
        return telefono

    def clean_asunto(self):
        asunto = self.cleaned_data.get('asunto', '').strip()
        if len(asunto) < 5:
            raise forms.ValidationError('El asunto debe tener al menos 5 caracteres.')
        return asunto

    def clean_mensaje(self):
        mensaje = self.cleaned_data.get('mensaje', '').strip()
        if len(mensaje) < 10:
            raise forms.ValidationError('El mensaje debe tener al menos 10 caracteres.')
        return mensaje