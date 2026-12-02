# core/models.py
from django.db import models
from django.utils import timezone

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
    def registrar_visita(cls, request):
        """Registra una nueva visita"""
        contador = cls.obtener_contador()
        
        # Verificar si es un nuevo día para resetear visitas_hoy
        hoy = timezone.now().date()
        if contador.ultima_actualizacion != hoy:
            contador.visitas_hoy = 0
        
        # Incrementar contadores
        contador.total_visitas += 1
        contador.visitas_hoy += 1
        contador.save()
        
        return contador