from django.contrib import admin
from .models import (
    AudienciaArchivo,
    AudienciaPublica,
    Concejal,
    Noticia,
    OrdenDia,
    Sesion,
    MensajeContacto,
    VisitaContador,
)

# CONCEJAL
@admin.register(Concejal)
class ConcejalAdmin(admin.ModelAdmin):
    list_display = ['apellido', 'nombre', 'partido', 'cargo', 'orden', 'activo']
    list_filter = ['cargo', 'partido', 'activo']
    search_fields = ['apellido', 'nombre', 'partido']
    ordering = ['orden', 'apellido']

# NOTICIA
@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'fecha_publicacion', 'estado']
    list_filter = ['estado', 'fecha_publicacion']
    search_fields = ['titulo', 'contenido']
    prepopulated_fields = {'slug': ('titulo',)}
    readonly_fields = ['fecha_publicacion']

# ORDEN DEL DÍA
@admin.register(OrdenDia)
class OrdenDiaAdmin(admin.ModelAdmin):
    list_display = ['numero', 'fecha', 'titulo', 'estado']
    list_filter = ['estado', 'fecha']
    search_fields = ['numero', 'titulo']
    readonly_fields = ['fecha_carga']

# SESIÓN
@admin.register(Sesion)
class SesionAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'fecha', 'lugar', 'activa']
    list_filter = ['activa', 'fecha']
    search_fields = ['titulo', 'descripcion']
    readonly_fields = ['fecha_carga']

# MENSAJE DE CONTACTO
@admin.register(MensajeContacto)
class MensajeContactoAdmin(admin.ModelAdmin):
    list_display = ['asunto', 'nombre', 'email', 'fecha', 'leido']
    list_filter = ['leido', 'fecha']
    search_fields = ['nombre', 'email', 'asunto', 'mensaje']
    readonly_fields = ['fecha']

# CONTADOR DE VISITAS
@admin.register(VisitaContador)
class VisitaContadorAdmin(admin.ModelAdmin):
    list_display = ['id', 'total_visitas', 'visitas_hoy', 'ultima_actualizacion', 'fecha_creacion']
    readonly_fields = ['total_visitas', 'visitas_hoy', 'ultima_actualizacion', 'fecha_creacion']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


class AudienciaArchivoInline(admin.TabularInline):
    model = AudienciaArchivo
    extra = 0
    max_num = AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA
    fields = ['titulo', 'archivo', 'orden']


@admin.register(AudienciaPublica)
class AudienciaPublicaAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'fecha', 'hora', 'lugar', 'estado']
    list_filter = ['estado', 'fecha']
    search_fields = ['titulo', 'descripcion', 'lugar']
    readonly_fields = ['fecha_carga', 'fecha_actualizacion']
    inlines = [AudienciaArchivoInline]