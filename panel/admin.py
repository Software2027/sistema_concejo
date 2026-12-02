from django.contrib import admin
from django.contrib.auth.hashers import make_password
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'role', 'is_active', 'fecha_creacion')
    list_filter = ('role', 'is_active')
    search_fields = ('username', 'email')
    ordering = ('username',)

    # Ocultar el campo password del formulario de edición (se maneja aparte)
    fields = ('username', 'email', 'password', 'role', 'is_active')

    def save_model(self, request, obj, form, change):
        """Cifra la contraseña automáticamente si se ingresó en texto plano"""
        raw = obj.password
        # Los hashes de Django empiezan con 'pbkdf2_', 'argon2', 'bcrypt', etc.
        if not raw.startswith(('pbkdf2_', 'argon2', 'bcrypt')):
            obj.password = make_password(raw)
        super().save_model(request, obj, form, change)