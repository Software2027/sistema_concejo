# core/views.py
from django.views.generic import TemplateView
from ciudadano.models import Noticia, Sesion, VisitaContador


class HomeView(TemplateView):
    template_name = 'index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Registrar la visita (CADA carga cuenta 1 visita)
        VisitaContador.registrar_visita()
        
        # Obtener datos para el contexto
        context['ultimas_noticias'] = Noticia.objects.filter(estado='publicada').order_by('-fecha_publicacion')[:3]
        context['proximas_sesiones'] = Sesion.objects.filter(
            activa=True
        ).order_by('-fecha_carga')[:1]
        
        return context