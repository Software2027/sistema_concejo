from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth.hashers import check_password

from ciudadano.models import *
from .models import *
from .forms import *
from .decorators import *
from .decorators import _verificar_sesion_activa



def _get_usuario(request):
    return Usuario.objects.filter(id=request.session.get('user_id'), is_active=True).first()


# ============================================
# AUTENTICACIÓN
# ============================================

def login_view(request):
    usuario_activo, _ = _verificar_sesion_activa(request)
    if usuario_activo:
        return redirect(reverse('panel:dashboard'))

    if request.method == 'POST':
        email    = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, 'Por favor completá todos los campos.')
            return render(request, 'login.html')

        usuario = Usuario.objects.filter(email=email).first()

        if usuario and check_password(password, usuario.password):
            if not usuario.is_active:
                messages.error(request, 'Tu cuenta está desactivada. Contactá al administrador.')
                return render(request, 'login.html')

            timeout_segundos = getattr(settings, 'SESSION_COOKIE_AGE', 1800)
            request.session.flush()
            request.session.cycle_key()
            request.session['user_id']       = usuario.id
            request.session['user_role']     = usuario.role
            request.session['user_name']     = usuario.username
            request.session['last_activity'] = int(timezone.now().timestamp())
            request.session.set_expiry(timeout_segundos)

            return redirect(reverse('panel:dashboard'))
        else:
            messages.error(request, 'Correo electrónico o contraseña incorrectos.')

    return render(request, 'login.html')

 
def logout_view(request):
    messages.info(request, 'Cerraste sesión correctamente.')
    request.session.flush()
    return redirect(reverse('panel:login'))


# ============================================
# DASHBOARD
# ============================================

@login_required_custom
def dashboard(request):
    usuario = _get_usuario(request)
    hoy     = timezone.now()

    total_concejales   = Concejal.objects.filter(activo=True).count()
    total_mensajes     = MensajeContacto.objects.count()
    mensajes_no_leidos = MensajeContacto.objects.filter(leido=False).count()
    proximas_sesiones  = Sesion.objects.filter(fecha__gte=hoy, activa=True).order_by('fecha')[:3]

    if usuario.es_admin():
        total_noticias   = Noticia.objects.count()
        total_ordenes    = OrdenDia.objects.count()
        ultimas_noticias = Noticia.objects.order_by('-fecha_publicacion')[:5]
        ultimas_ordenes  = OrdenDia.objects.order_by('-fecha_carga')[:5]
    elif usuario.es_secretaria():
        total_noticias   = Noticia.objects.filter(creado_por=usuario).count()
        total_ordenes    = OrdenDia.objects.filter(creado_por=usuario).count()
        ultimas_noticias = Noticia.objects.filter(creado_por=usuario).order_by('-fecha_publicacion')[:5]
        ultimas_ordenes  = OrdenDia.objects.filter(creado_por=usuario).order_by('-fecha_carga')[:5]
    else:
        # Concejal
        total_noticias   = 0
        total_ordenes    = OrdenDia.objects.count()
        ultimas_noticias = Noticia.objects.none()
        ultimas_ordenes  = OrdenDia.objects.order_by('-fecha_carga')[:5]

    ultimos_mensajes = MensajeContacto.objects.order_by('-fecha')[:5]

    context = {
        'usuario':            usuario,
        'total_concejales':   total_concejales,
        'total_noticias':     total_noticias,
        'total_ordenes':      total_ordenes,
        'total_mensajes':     total_mensajes,
        'mensajes_no_leidos': mensajes_no_leidos,
        'ultimas_noticias':   ultimas_noticias,
        'ultimas_ordenes':    ultimas_ordenes,
        'ultimos_mensajes':   ultimos_mensajes,
        'proximas_sesiones':  proximas_sesiones,
        'menu_list':          True,
    }
    return render(request, 'dashboard.html', context)


# ============================================
# CONCEJALES  (solo admin)
# ============================================

@admin_required
def concejales_lista(request):
    concejales_list = Concejal.objects.all().order_by('-id')
    paginator  = Paginator(concejales_list, 10)
    concejales = paginator.get_page(request.GET.get('page'))
    return render(request, 'concejales/lista.html', {
        'concejales':    concejales,
        'cargo_choices': Concejal.CARGO_CHOICES,
    })


@admin_required
def concejal_crear(request):
    if request.method == 'POST':
        form = ConcejalForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Concejal creado correctamente.')
            return redirect('panel:concejales_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = ConcejalForm()
    return render(request, 'concejales/form.html', {'form': form, 'accion': 'Crear'})


@admin_required
def concejal_editar(request, pk):
    concejal = get_object_or_404(Concejal, pk=pk)
    if request.method == 'POST':
        form = ConcejalForm(request.POST, request.FILES, instance=concejal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Concejal actualizado correctamente.')
            return redirect('panel:concejales_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = ConcejalForm(instance=concejal)
    return render(request, 'concejales/form.html', {
        'form': form, 'accion': 'Editar', 'concejal': concejal,
    })


@admin_required
def concejal_eliminar(request, pk):
    concejal = get_object_or_404(Concejal, pk=pk)
    if request.method == 'POST':
        nombre = concejal.get_nombre_completo()
        concejal.delete()
        messages.success(request, f'Concejal "{nombre}" eliminado correctamente.')
        return redirect('panel:concejales_lista')
    return render(request, 'concejales/confirmar_eliminar.html', {
        'objeto': concejal, 'tipo': 'concejal', 'cancelar_url': 'panel:concejales_lista',
    })
# ============================================
# NOTICIAS  (admin: todo | secretaría: crear/editar propias sin publicar)
# ============================================

@admin_or_secretaria_required
def noticias_lista(request):
    usuario = _get_usuario(request)
    # Ordenar por fecha_publicacion DESC (más reciente primero)
    qs = Noticia.objects.all().order_by('-fecha_publicacion') if usuario.es_admin() else Noticia.objects.filter(creado_por=usuario).order_by('-fecha_publicacion')

    q      = request.GET.get('q', '').strip()
    año    = request.GET.get('año', '')
    mes    = request.GET.get('mes', '')
    estado = request.GET.get('estado', '')

    if q:
        qs = qs.filter(titulo__icontains=q)
    if año:
        qs = qs.filter(fecha_publicacion__year=año)
    if mes:
        qs = qs.filter(fecha_publicacion__month=mes)
    if estado in ('publicada', 'borrador'):
        qs = qs.filter(estado=estado)

    paginator        = Paginator(qs, 10)
    noticias         = paginator.get_page(request.GET.get('page'))
    años_disponibles = Noticia.objects.dates('fecha_publicacion', 'year', order='DESC')

    context = {
        'usuario':          usuario,
        'noticias':         noticias,
        'años_disponibles': años_disponibles,
        'filtro_q':         q,
        'filtro_año':       año,
        'filtro_mes':       mes,
        'filtro_estado':    estado,
        'meses': [
            (1,'Enero'),(2,'Febrero'),(3,'Marzo'),(4,'Abril'),
            (5,'Mayo'),(6,'Junio'),(7,'Julio'),(8,'Agosto'),
            (9,'Septiembre'),(10,'Octubre'),(11,'Noviembre'),(12,'Diciembre'),
        ],
    }
    return render(request, 'noticias/lista.html', context)


@admin_or_secretaria_required
def noticia_crear(request):
    usuario = _get_usuario(request)

    if request.method == 'POST':
        form = NoticiaForm(request.POST, request.FILES, usuario=usuario)
        form._usuario_role = usuario.role
        if form.is_valid():
            noticia = form.save(commit=False)
            noticia.creado_por = usuario
            if usuario.es_secretaria():
                noticia.estado = Noticia.ESTADO_BORRADOR
            noticia.save()
            if usuario.es_secretaria():
                messages.success(request, f'Noticia "{noticia.titulo}" guardada como borrador. El administrador deberá publicarla.')
            else:
                messages.success(request, f'Noticia "{noticia.titulo}" creada correctamente.')
            return redirect('panel:noticias_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = NoticiaForm(usuario=usuario)

    return render(request, 'noticias/form.html', {
        'form': form, 'accion': 'Crear', 'usuario': usuario,
    })


@admin_or_secretaria_required
def noticia_editar(request, pk):
    usuario = _get_usuario(request)
    noticia = get_object_or_404(Noticia, pk=pk)

    if usuario.es_secretaria() and noticia.creado_por != usuario:
        messages.error(request, 'No tenés permiso para editar esta noticia.')
        return redirect('panel:noticias_lista')

    if request.method == 'POST':
        form = NoticiaForm(request.POST, request.FILES, instance=noticia, usuario=usuario)
        form._usuario_role = usuario.role
        if form.is_valid():
            noticia = form.save(commit=False)
            if usuario.es_secretaria():
                noticia.estado = Noticia.ESTADO_BORRADOR
            noticia.save()
            messages.success(request, f'Noticia "{noticia.titulo}" actualizada correctamente.')
            return redirect('panel:noticias_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = NoticiaForm(instance=noticia, usuario=usuario)

    return render(request, 'noticias/form.html', {
        'form': form, 'accion': 'Editar', 'noticia': noticia, 'usuario': usuario,
    })


@admin_required
def noticia_eliminar(request, pk):
    noticia = get_object_or_404(Noticia, pk=pk)
    if request.method == 'POST':
        titulo = noticia.titulo
        noticia.delete()
        messages.success(request, f'Noticia "{titulo}" eliminada correctamente.')
        return redirect('panel:noticias_lista')
    return render(request, 'noticias/confirmar_eliminar.html', {
        'objeto': noticia, 'tipo': 'noticia', 'cancelar_url': 'panel:noticias_lista',
    })


# ============================================
# ÓRDENES DEL DÍA
# ============================================

@admin_or_secretaria_required
def ordenes_lista(request):
    usuario = _get_usuario(request)
    qs = OrdenDia.objects.all().order_by('-fecha_carga')

    q      = request.GET.get('q', '').strip()
    año    = request.GET.get('año', '')
    mes    = request.GET.get('mes', '')
    estado = request.GET.get('estado', '')

    if q:
        qs = qs.filter(Q(numero__icontains=q) | Q(titulo__icontains=q))
    if año:
        qs = qs.filter(fecha__year=año)
    if mes:
        qs = qs.filter(fecha__month=mes)
    if estado in ('publicada', 'pendiente'):
        qs = qs.filter(estado=estado)

    paginator        = Paginator(qs, 10)
    ordenes          = paginator.get_page(request.GET.get('page'))
    años_disponibles = OrdenDia.objects.dates('fecha', 'year', order='DESC')

    context = {
        'usuario':          usuario,
        'ordenes':          ordenes,
        'años_disponibles': años_disponibles,
        'filtro_q':         q,
        'filtro_año':       año,
        'filtro_mes':       mes,
        'filtro_estado':    estado,
        'meses': [
            (1,'Enero'),(2,'Febrero'),(3,'Marzo'),(4,'Abril'),
            (5,'Mayo'),(6,'Junio'),(7,'Julio'),(8,'Agosto'),
            (9,'Septiembre'),(10,'Octubre'),(11,'Noviembre'),(12,'Diciembre'),
        ],
    }
    return render(request, 'ordenes/lista.html', context)


@admin_or_secretaria_required
def orden_crear(request):
    usuario = _get_usuario(request)

    if request.method == 'POST':
        form = OrdenDiaForm(request.POST, request.FILES, usuario=usuario)
        form._usuario_role = usuario.role
        if form.is_valid():
            orden = form.save(commit=False)
            orden.creado_por = usuario
            if usuario.es_secretaria():
                orden.estado = OrdenDia.ESTADO_PENDIENTE
            orden.save()
            if usuario.es_secretaria():
                messages.success(request, f'Orden {orden.numero} guardada. Quedará pendiente de aprobación por el administrador.')
            else:
                messages.success(request, f'Orden {orden.numero} cargada correctamente.')
            return redirect('panel:ordenes_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = OrdenDiaForm(usuario=usuario)

    return render(request, 'ordenes/form.html', {
        'form': form, 'accion': 'Cargar', 'usuario': usuario,
    })


@admin_or_secretaria_required
def orden_editar(request, pk):
    usuario = _get_usuario(request)
    orden   = get_object_or_404(OrdenDia, pk=pk)

    if usuario.es_secretaria() and orden.creado_por != usuario:
        messages.error(request, 'No tenés permiso para editar esta orden.')
        return redirect('panel:ordenes_lista')

    if request.method == 'POST':
        form = OrdenDiaForm(request.POST, request.FILES, instance=orden, usuario=usuario)
        form._usuario_role = usuario.role
        if form.is_valid():
            orden = form.save(commit=False)
            if usuario.es_secretaria():
                orden.estado = OrdenDia.ESTADO_PENDIENTE
            orden.save()
            messages.success(request, f'Orden {orden.numero} actualizada correctamente.')
            return redirect('panel:ordenes_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = OrdenDiaForm(instance=orden, usuario=usuario)

    return render(request, 'ordenes/form.html', {
        'form': form, 'accion': 'Editar', 'orden': orden, 'usuario': usuario,
    })


@admin_required
def orden_eliminar(request, pk):
    orden = get_object_or_404(OrdenDia, pk=pk)
    if request.method == 'POST':
        referencia = orden.numero
        orden.delete()
        messages.success(request, f'Orden "{referencia}" eliminada correctamente.')
        return redirect('panel:ordenes_lista')
    return render(request, 'ordenes/confirmar_eliminar.html', {
        'objeto': orden, 'tipo': 'orden del día', 'cancelar_url': 'panel:ordenes_lista',
    })


# ── Solo lectura para concejales ─────────────────────────────────────────────

@admin_or_concejal_required
def ordenes_concejal(request):
    """Concejales ven todas las órdenes: publicadas + pendientes."""
    usuario = _get_usuario(request)
    # Ordenar por fecha_carga DESC (más reciente primero)
    qs = OrdenDia.objects.all().order_by('-fecha_carga')

    q   = request.GET.get('q', '').strip()
    año = request.GET.get('año', '')
    mes = request.GET.get('mes', '')

    if q:
        qs = qs.filter(Q(numero__icontains=q) | Q(titulo__icontains=q))
    if año:
        qs = qs.filter(fecha__year=año)
    if mes:
        qs = qs.filter(fecha__month=mes)

    paginator        = Paginator(qs, 10)
    ordenes          = paginator.get_page(request.GET.get('page'))
    años_disponibles = OrdenDia.objects.dates('fecha', 'year', order='DESC')

    context = {
        'usuario':          usuario,
        'ordenes':          ordenes,
        'años_disponibles': años_disponibles,
        'filtro_q':         q,
        'filtro_año':       año,
        'filtro_mes':       mes,
        'solo_lectura':     True,
        'meses': [
            (1,'Enero'),(2,'Febrero'),(3,'Marzo'),(4,'Abril'),
            (5,'Mayo'),(6,'Junio'),(7,'Julio'),(8,'Agosto'),
            (9,'Septiembre'),(10,'Octubre'),(11,'Noviembre'),(12,'Diciembre'),
        ],
    }
    return render(request, 'ordenes/lista.html', context)



# ============================================
# MENSAJES  (admin + secretaría)
# ============================================

@admin_or_secretaria_required
def mensajes_lista(request):
    usuario = _get_usuario(request)
    qs = MensajeContacto.objects.all().order_by('-fecha')

    estado = request.GET.get('estado', '')
    q      = request.GET.get('q', '').strip()

    if estado == 'leidos':
        qs = qs.filter(leido=True)
    elif estado == 'no_leidos':
        qs = qs.filter(leido=False)
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q) | Q(email__icontains=q) |
            Q(asunto__icontains=q) | Q(mensaje__icontains=q)
        )

    paginator       = Paginator(qs, 15)
    mensajes        = paginator.get_page(request.GET.get('page'))
    total_no_leidos = MensajeContacto.objects.filter(leido=False).count()

    return render(request, 'contacto/mensajes.html', {
        'usuario':         usuario,
        'mensajes':        mensajes,
        'total_no_leidos': total_no_leidos,
        'filtro_estado':   estado,
        'filtro_q':        q,
    })


@admin_or_secretaria_required
def mensaje_detalle(request, pk):
    mensaje = get_object_or_404(MensajeContacto, pk=pk)
    if not mensaje.leido:
        mensaje.leido = True
        mensaje.save()
    anterior  = MensajeContacto.objects.filter(fecha__gt=mensaje.fecha).order_by('fecha').first()
    siguiente = MensajeContacto.objects.filter(fecha__lt=mensaje.fecha).order_by('-fecha').first()
    return render(request, 'contacto/detalle_mensaje.html', {
        'mensaje':   mensaje,
        'anterior':  anterior,
        'siguiente': siguiente,
        'usuario':   _get_usuario(request),
    })


@admin_or_secretaria_required
def mensaje_marcar_leido(request, pk):
    mensaje = get_object_or_404(MensajeContacto, pk=pk)
    if request.method == 'POST':
        mensaje.leido = not mensaje.leido
        mensaje.save()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'leido': mensaje.leido})
        messages.success(request, f'Mensaje marcado como {"leído" if mensaje.leido else "no leído"}')
        return redirect('panel:mensajes_lista')
    return redirect('panel:mensajes_lista')

# ============================================
# MI PERFIL  (concejal + secretaría)
# ============================================

@login_required_custom 
def mi_perfil(request):
    """
    Concejal y Secretaría editan su ficha pública (ciudadano.Concejal).
    Solo pueden modificar sus datos personales (nombre, foto, bio, contacto).
    Los campos institucionales (cargo, partido, activo, período) son de solo
    lectura: únicamente el admin los cambia desde la gestión de Concejales.
    Si el usuario no tiene ficha vinculada, solo puede cambiar su contraseña.
    """
    usuario = _get_usuario(request)

    if usuario.es_admin():
        messages.info(request, 'El administrador gestiona su cuenta desde el panel.')
        return redirect(reverse('panel:dashboard'))

    ficha = usuario.concejal  # None si no tiene ficha vinculada aún

    # ── Ficha pública ─────────────────────────────────────────────────────────
    if ficha:
        if request.method == 'POST' and 'guardar_perfil' in request.POST:
            form_perfil = MiPerfilForm(request.POST, request.FILES, instance=ficha)
            if form_perfil.is_valid():
                form_perfil.save()
                messages.success(request, 'Tu perfil fue actualizado correctamente.')
                return redirect(reverse('panel:mi_perfil'))
            messages.error(request, 'Por favor, corregí los errores del formulario.')
        else:
            form_perfil = MiPerfilForm(instance=ficha)
    else:
        form_perfil = None

    return render(request, 'mi_perfil.html', {
        'usuario':     usuario,
        'ficha':       ficha,
        'form_perfil': form_perfil,
    })
    
# ============================================
# PRÓXIMA SESIÓN  (admin + secretaría)
# ============================================

@admin_or_secretaria_required
def sesiones_lista(request):
    usuario = _get_usuario(request)
    qs = Sesion.objects.all().order_by('-fecha_carga')

    q   = request.GET.get('q', '').strip()
    año = request.GET.get('año', '')

    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(lugar__icontains=q))
    if año:
        qs = qs.filter(fecha__year=año)

    paginator        = Paginator(qs, 10)
    sesiones         = paginator.get_page(request.GET.get('page'))
    años_disponibles = Sesion.objects.dates('fecha', 'year', order='DESC')

    context = {
        'usuario':          usuario,
        'sesiones':         sesiones,
        'años_disponibles': años_disponibles,
        'filtro_q':         q,
        'filtro_año':       año,
    }
    return render(request, 'sesiones/lista.html', context)


@admin_or_secretaria_required
def sesion_crear(request):
    usuario = _get_usuario(request)
    if request.method == 'POST':
        form = SesionForm(request.POST, request.FILES)
        if form.is_valid():
            sesion = form.save(commit=False)
            sesion.creado_por = usuario
            sesion.save()
            messages.success(request, f'Sesión "{sesion.titulo}" creada correctamente.')
            return redirect('panel:sesiones_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = SesionForm()
    return render(request, 'sesiones/form.html', {
        'form': form, 'accion': 'Crear', 'usuario': usuario,
    })


@admin_or_secretaria_required
def sesion_editar(request, pk):
    usuario = _get_usuario(request)
    sesion  = get_object_or_404(Sesion, pk=pk)
    if request.method == 'POST':
        form = SesionForm(request.POST, request.FILES, instance=sesion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Sesión "{sesion.titulo}" actualizada correctamente.')
            return redirect('panel:sesiones_lista')
        messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = SesionForm(instance=sesion)
    return render(request, 'sesiones/form.html', {
        'form': form, 'accion': 'Editar', 'sesion': sesion, 'usuario': usuario,
    })


@admin_or_secretaria_required
def sesion_eliminar(request, pk):
    sesion = get_object_or_404(Sesion, pk=pk)
    if request.method == 'POST':
        titulo = sesion.titulo
        sesion.delete()
        messages.success(request, f'Sesión "{titulo}" eliminada correctamente.')
        return redirect('panel:sesiones_lista')
    return render(request, 'sesiones/confirmar_eliminar.html', {
        'objeto': sesion, 'tipo': 'sesión', 'cancelar_url': 'panel:sesiones_lista',
    })
    
# ============================================
# AUDIENCIAS PÚBLICAS (admin + secretaría)
# ============================================

@admin_or_secretaria_required
def audiencias_lista(request):
    usuario = _get_usuario(request)
    
    # Admin ve todas, secretaría solo las suyas
    if usuario.es_admin():
        qs = AudienciaPublica.objects.prefetch_related('archivos').order_by('-fecha', '-hora')
    else:
        qs = AudienciaPublica.objects.filter(creado_por=usuario).prefetch_related('archivos').order_by('-fecha', '-hora')

    # Filtros
    q = request.GET.get('q', '').strip()
    año = request.GET.get('año', '')
    mes = request.GET.get('mes', '')
    estado = request.GET.get('estado', '')

    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(lugar__icontains=q) | Q(descripcion__icontains=q))
    if año:
        qs = qs.filter(fecha__year=año)
    if mes:
        qs = qs.filter(fecha__month=mes)
    if estado in ('borrador', 'publicada', 'cancelada'):
        qs = qs.filter(estado=estado)

    paginator = Paginator(qs, 10)
    audiencias = paginator.get_page(request.GET.get('page'))
    años_disponibles = AudienciaPublica.objects.dates('fecha', 'year', order='DESC')

    context = {
        'usuario': usuario,
        'audiencias': audiencias,
        'años_disponibles': años_disponibles,
        'filtro_q': q,
        'filtro_año': año,
        'filtro_mes': mes,
        'filtro_estado': estado,
        'meses': [
            (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
            (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
            (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
        ],
    }
    return render(request, 'audiencias/lista.html', context)


@admin_or_secretaria_required
def audiencia_crear(request):
    usuario = _get_usuario(request)

    if request.method == 'POST':
        form = AudienciaPublicaForm(request.POST, request.FILES, usuario=usuario)
        form._usuario_role = usuario.role
        formset = AudienciaArchivoFormSet(request.POST, request.FILES, prefix='archivos')
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                audiencia = form.save(commit=False)
                audiencia.creado_por = usuario
                if usuario.es_secretaria():
                    audiencia.estado = AudienciaPublica.ESTADO_BORRADOR
                audiencia.save()

                formset.instance = audiencia
                archivos = formset.save(commit=False)
                for idx, adjunto in enumerate(archivos, start=1):
                    adjunto.audiencia = audiencia
                    adjunto.orden = idx
                    adjunto.save()

            if usuario.es_secretaria():
                messages.success(request, f'Audiencia "{audiencia.titulo}" guardada como borrador. El administrador deberá publicarla.')
            else:
                messages.success(request, f'Audiencia "{audiencia.titulo}" creada correctamente.')
            return redirect('panel:audiencias_lista')
        else:
            messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = AudienciaPublicaForm(usuario=usuario)
        formset = AudienciaArchivoFormSet(prefix='archivos')

    return render(request, 'audiencias/form.html', {
        'form': form,
        'formset': formset,
        'max_archivos': AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA,
        'max_tamano_mb': AudienciaArchivoForm.MAX_TAMANO_ARCHIVO_MB,
        'accion': 'Crear',
        'usuario': usuario,
    })


@admin_or_secretaria_required
def audiencia_editar(request, pk):
    usuario = _get_usuario(request)
    audiencia = get_object_or_404(AudienciaPublica.objects.prefetch_related('archivos'), pk=pk)

    # Secretaria solo puede editar sus propias audiencias
    if usuario.es_secretaria() and audiencia.creado_por != usuario:
        messages.error(request, 'No tenés permiso para editar esta audiencia.')
        return redirect('panel:audiencias_lista')

    if request.method == 'POST':
        form = AudienciaPublicaForm(request.POST, request.FILES, instance=audiencia, usuario=usuario)
        form._usuario_role = usuario.role
        formset = AudienciaArchivoFormSet(request.POST, request.FILES, instance=audiencia, prefix='archivos')
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                audiencia = form.save(commit=False)
                if usuario.es_secretaria():
                    audiencia.estado = AudienciaPublica.ESTADO_BORRADOR
                if form.cleaned_data.get('eliminar_imagen') and 'imagen' not in request.FILES:
                    audiencia.imagen = None
                audiencia.save()

                archivos = formset.save(commit=False)

                # Eliminar registros y archivos físicos marcados para borrar
                for obj_eliminar in formset.deleted_objects:
                    obj_eliminar.delete()

                # Guardar archivos nuevos o actualizados (el reemplazo borra el archivo físico anterior)
                ultimo_orden = audiencia.archivos.count()
                for adjunto in archivos:
                    adjunto.audiencia = audiencia
                    if not adjunto.pk and not adjunto.orden:
                        ultimo_orden += 1
                        adjunto.orden = ultimo_orden
                    adjunto.save()

            messages.success(request, f'Audiencia "{audiencia.titulo}" actualizada correctamente.')
            return redirect('panel:audiencias_lista')
        else:
            messages.error(request, 'Por favor, corregí los errores del formulario.')
    else:
        form = AudienciaPublicaForm(instance=audiencia, usuario=usuario)
        formset = AudienciaArchivoFormSet(instance=audiencia, prefix='archivos')

    return render(request, 'audiencias/form.html', {
        'form': form,
        'formset': formset,
        'max_archivos': AudienciaArchivo.MAX_ARCHIVOS_POR_AUDIENCIA,
        'max_tamano_mb': AudienciaArchivoForm.MAX_TAMANO_ARCHIVO_MB,
        'accion': 'Editar',
        'audiencia': audiencia,
        'usuario': usuario,
    })


@admin_required
def audiencia_eliminar(request, pk):
    audiencia = get_object_or_404(AudienciaPublica.objects.prefetch_related('archivos'), pk=pk)
    if request.method == 'POST':
        titulo = audiencia.titulo
        audiencia.delete()
        messages.success(request, f'Audiencia "{titulo}" eliminada correctamente.')
        return redirect('panel:audiencias_lista')
    return render(request, 'audiencias/confirmar_eliminar.html', {
        'objeto': audiencia, 
        'tipo': 'audiencia pública', 
        'cancelar_url': 'panel:audiencias_lista',
    })


@admin_required
def audiencia_publicar(request, pk):
    """Vista rápida para publicar/cancelar una audiencia desde el listado (solo admin)"""
    audiencia = get_object_or_404(AudienciaPublica, pk=pk)
    
    if request.method == 'POST':
        accion = request.POST.get('accion', 'publicar')
        if accion == 'publicar':
            audiencia.estado = AudienciaPublica.ESTADO_PUBLICADA
            mensaje = f'Audiencia "{audiencia.titulo}" publicada correctamente.'
        elif accion == 'cancelar':
            audiencia.estado = AudienciaPublica.ESTADO_CANCELADA
            mensaje = f'Audiencia "{audiencia.titulo}" cancelada.'
        else:
            audiencia.estado = AudienciaPublica.ESTADO_BORRADOR
            mensaje = f'Audiencia "{audiencia.titulo}" vuelta a borrador.'
        audiencia.save()
        messages.success(request, mensaje)
    return redirect('panel:audiencias_lista')