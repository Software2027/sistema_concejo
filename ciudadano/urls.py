# ciudadano/urls.py
from django.urls import path
from . import views

app_name = 'ciudadano'  

urlpatterns = [
    path('concejales/', views.concejales, name='concejales'),
    path('concejales/<int:pk>/',     views.detalle_concejal,  name='detalle_concejal'),
    path('noticias/', views.noticias, name='noticias'),
    path('noticias/<int:pk>/', views.detalle_noticia, name='detalle_noticia'),
    path('ordenes-dia/', views.ordenes_dia, name='ordenes_dia'),
    path('contacto/', views.contacto, name='contacto'),
    path('audiencias/', views.audiencias, name='audiencias'),
    path('audiencias/<int:pk>/', views.detalle_audiencia, name='detalle_audiencia'),
]