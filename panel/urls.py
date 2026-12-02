# panel/urls.py
from django.urls import path
from . import views

app_name = 'panel'

urlpatterns = [
    # Autenticación
    path('login/',   views.login_view,  name='login'),
    path('logout/',  views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Concejales (solo admin)
    path('concejales/',                   views.concejales_lista,  name='concejales_lista'),
    path('concejales/nuevo/',             views.concejal_crear,    name='concejal_crear'),
    path('concejales/<int:pk>/editar/',   views.concejal_editar,   name='concejal_editar'),
    path('concejales/<int:pk>/eliminar/', views.concejal_eliminar, name='concejal_eliminar'),

    # Perfil propio (secretaría y concejal)
    path('mi-perfil/', views.mi_perfil, name='mi_perfil'),

    # Noticias (admin + secretaría)
    path('noticias/',                   views.noticias_lista,   name='noticias_lista'),
    path('noticias/nueva/',             views.noticia_crear,    name='noticia_crear'),
    path('noticias/<int:pk>/editar/',   views.noticia_editar,   name='noticia_editar'),
    path('noticias/<int:pk>/eliminar/', views.noticia_eliminar, name='noticia_eliminar'),

    # Órdenes — rutas fijas ANTES que las de parámetro <int:pk>
    path('ordenes/',             views.ordenes_lista,    name='ordenes_lista'),
    path('ordenes/nueva/',       views.orden_crear,      name='orden_crear'),
    path('ordenes/mis-ordenes/', views.ordenes_concejal, name='ordenes_concejal'),
    path('ordenes/<int:pk>/editar/',   views.orden_editar,   name='orden_editar'),
    path('ordenes/<int:pk>/eliminar/', views.orden_eliminar, name='orden_eliminar'),

    # Mensajes (admin + secretaría)
    path('mensajes/',                views.mensajes_lista,       name='mensajes_lista'),
    path('mensajes/<int:pk>/',       views.mensaje_detalle,      name='mensaje_detalle'),
    path('mensajes/<int:pk>/leido/', views.mensaje_marcar_leido, name='mensaje_marcar_leido'),
    
    # Próxima Sesión (admin + secretaría)
    path('sesiones/',                    views.sesiones_lista,  name='sesiones_lista'),
    path('sesiones/nueva/',              views.sesion_crear,    name='sesion_crear'),
    path('sesiones/<int:pk>/editar/',    views.sesion_editar,   name='sesion_editar'),
    path('sesiones/<int:pk>/eliminar/',  views.sesion_eliminar, name='sesion_eliminar'),
    
    # Audiencias Públicas
    path('audiencias/', views.audiencias_lista, name='audiencias_lista'),
    path('audiencias/crear/', views.audiencia_crear, name='audiencia_crear'),
    path('audiencias/editar/<int:pk>/', views.audiencia_editar, name='audiencia_editar'),
    path('audiencias/eliminar/<int:pk>/', views.audiencia_eliminar, name='audiencia_eliminar'),
    path('audiencias/publicar/<int:pk>/', views.audiencia_publicar, name='audiencia_publicar'),
]