# core/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views

# NO incluyas app_name = 'core'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('panel/', include('panel.urls')),  # Sin namespace por ahora
    path('', views.HomeView.as_view(), name='home'),  # La vista principal
    path('ciudadano/', include('ciudadano.urls', namespace='ciudadano')),  # Sin namespace por ahora
]

# Servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)