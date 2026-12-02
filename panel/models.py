from django.db import models


class Usuario(models.Model):
    ROLES = (
        ('admin',      'Administrador'),
        ('secretaria', 'Secretaría Parlamentaria'),
        ('concejal',   'Concejal'),
    )

    username       = models.CharField(max_length=150, verbose_name='Nombre de usuario')
    email          = models.EmailField(unique=True, verbose_name='Correo electrónico')
    password       = models.CharField(max_length=255, verbose_name='Contraseña')
    role           = models.CharField(max_length=20, choices=ROLES, default='admin', verbose_name='Rol')
    is_active      = models.BooleanField(default=True, verbose_name='Activo')
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')

    # ── Ficha pública vinculada (concejal o secretaría) ────────────────────────
    # Ambos roles pueden tener una ficha en ciudadano.Concejal.
    # El admin gestiona esta vinculación desde el formulario de Concejal.
    concejal = models.OneToOneField(
        'ciudadano.Concejal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='usuario',
        verbose_name='Ficha pública vinculada',
        help_text='Ficha pública asociada a este usuario (concejal o secretaría).',
    )

    class Meta:
        verbose_name        = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def es_admin(self):
        return self.role == 'admin'

    def es_secretaria(self):
        return self.role == 'secretaria'

    def es_concejal(self):
        return self.role == 'concejal'

    def tiene_ficha(self):
        return self.concejal_id is not None