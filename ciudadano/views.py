# ciudadano/views.py
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import *
from .forms import *


def concejales(request):
    lista = Concejal.objects.filter(activo=True).order_by('orden', 'apellido')
    partidos_dict = {}
    for concejal in lista:
        clave = concejal.partido.strip()
        if clave not in partidos_dict:
            partidos_dict[clave] = []
        partidos_dict[clave].append(concejal)

    partidos = [
        {'nombre': nombre, 'concejales': miembros}
        for nombre, miembros in partidos_dict.items()
    ]
 
    return render(request, 'concejales.html', {'partidos': partidos})
 
 
def detalle_concejal(request, pk):
    concejal = get_object_or_404(Concejal, pk=pk, activo=True)
    return render(request, 'detalle_concejal.html', {'concejal': concejal})


def noticias(request):
    queryset = Noticia.objects.filter(estado='publicada')

    # Búsqueda por texto
    q = request.GET.get('q', '').strip()
    if q:
        queryset = queryset.filter(
            Q(titulo__icontains=q) | Q(contenido__icontains=q)
        )

    # Paginación (6 noticias por página)
    paginator = Paginator(queryset, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'noticias.html', {
        'page_obj': page_obj,
        'q': q,
    })


def detalle_noticia(request, pk):
    noticia = get_object_or_404(Noticia, pk=pk, estado='publicada')

    # Noticias recientes para el sidebar (excluyendo la actual)
    recientes = Noticia.objects.filter(estado='publicada').exclude(pk=pk)[:4]

    # Noticias relacionadas (las 3 anteriores/siguientes más cercanas)
    relacionadas = Noticia.objects.filter(estado='publicada').exclude(pk=pk)[:3]

    return render(request, 'detalle_noticia.html', {
        'noticia': noticia,
        'recientes': recientes,
        'relacionadas': relacionadas,
    })


def ordenes_dia(request):
    queryset = OrdenDia.objects.filter(estado='publicada')

    # Filtros por año y mes
    anio = request.GET.get('anio', '').strip()
    mes  = request.GET.get('mes', '').strip()
    q    = request.GET.get('q', '').strip()

    if anio:
        queryset = queryset.filter(fecha__year=anio)
    if mes:
        queryset = queryset.filter(fecha__month=mes)
    if q:
        queryset = queryset.filter(
            Q(titulo__icontains=q) | Q(numero__icontains=q)
        )

    # Años disponibles para el selector
    anios_disponibles = (
        OrdenDia.objects
        .filter(estado='publicada')
        .dates('fecha', 'year', order='DESC')
    )

    # Paginación (10 órdenes por página)
    paginator = Paginator(queryset, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'ordenes_dia.html', {
        'page_obj': page_obj,
        'anios_disponibles': anios_disponibles,
        'anio': anio,
        'mes': mes,
        'q': q,
    })


def contacto(request):
    if request.method == 'POST':
        form = ContactoForm(request.POST)
        
        # Verificar consentimiento (validación adicional)
        consentimiento = request.POST.get('consentimiento')
        if not consentimiento:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': {'consentimiento': ['Debes aceptar la política de privacidad']},
                    'message': 'Por favor, acepta la política de privacidad.'
                })
            else:
                messages.error(request, 'Debes aceptar la política de privacidad.')
                return render(request, 'contacto.html', {'form': form})
        
        # Si es solicitud AJAX
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            if form.is_valid():
                form.save()
                return JsonResponse({
                    'success': True,
                    'message': '¡Mensaje enviado con éxito! Nos contactaremos a la brevedad.'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors,
                    'message': 'Por favor, corrige los errores del formulario.'
                })
        else:
            # Solicitud normal (POST tradicional)
            if form.is_valid():
                form.save()
                messages.success(request, '¡Mensaje enviado con éxito! Nos contactaremos a la brevedad.')
                return redirect('ciudadano:contacto')
            else:
                messages.error(request, 'Por favor, corrige los errores del formulario.')
    else:
        form = ContactoForm()
    
    return render(request, 'contacto.html', {'form': form})


def audiencias(request):
    """
    Listado de audiencias públicas publicadas.
    """
    queryset = AudienciaPublica.objects.filter(estado='publicada').prefetch_related('archivos')

    # Búsqueda por texto
    q = request.GET.get('q', '').strip()
    if q:
        queryset = queryset.filter(
            Q(titulo__icontains=q) | 
            Q(descripcion__icontains=q) | 
            Q(lugar__icontains=q)
        )

    # Filtros por año y mes
    anio = request.GET.get('anio', '').strip()
    mes = request.GET.get('mes', '').strip()

    if anio:
        queryset = queryset.filter(fecha__year=anio)
    if mes:
        queryset = queryset.filter(fecha__month=mes)

    # Años disponibles para el selector
    anios_disponibles = (
        AudienciaPublica.objects
        .filter(estado='publicada')
        .dates('fecha', 'year', order='DESC')
    )

    # Paginación (6 audiencias por página)
    paginator = Paginator(queryset, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'audiencias.html', {
        'page_obj': page_obj,
        'q': q,
        'anio': anio,
        'mes': mes,
        'anios_disponibles': anios_disponibles,
    })


def detalle_audiencia(request, pk):
    """
    Detalle de una audiencia pública.
    """
    audiencia = get_object_or_404(
        AudienciaPublica.objects.prefetch_related('archivos'),
        pk=pk,
        estado='publicada',
    )

    # Audiencias recientes para el sidebar (excluyendo la actual)
    recientes = AudienciaPublica.objects.filter(estado='publicada').exclude(pk=pk)[:4]

    # Audiencias relacionadas (las 3 anteriores/siguientes más cercanas)
    relacionadas = AudienciaPublica.objects.filter(estado='publicada').exclude(pk=pk)[:3]

    return render(request, 'detalle_audiencia.html', {
        'audiencia': audiencia,
        'recientes': recientes,
        'relacionadas': relacionadas,
    })