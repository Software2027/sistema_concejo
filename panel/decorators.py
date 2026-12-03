from functools import wraps
from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from .models import Usuario


def _verificar_sesion_activa(request):
    """
    Valida la sesión actual del panel:
      - Que exista user_id en la sesión.
      - Que no haya superado el tiempo máximo de inactividad (SESSION_COOKIE_AGE).
      - Que el usuario exista y siga activo (is_active=True).
    Si es válida, renueva last_activity y la expiración de la sesión.

    Retorna una tupla: (usuario | None, motivo)
      motivo ∈ {'ok', 'sin_sesion', 'expirada', 'inactiva'}
    """
    user_id = request.session.get('user_id')
    if not user_id:
        return None, 'sin_sesion'

    timeout_segundos = getattr(settings, 'SESSION_COOKIE_AGE', 1800)
    ahora = int(timezone.now().timestamp())
    ultima_actividad = request.session.get('last_activity')

    if ultima_actividad is not None and (ahora - int(ultima_actividad)) > timeout_segundos:
        request.session.flush()
        return None, 'expirada'

    usuario = Usuario.objects.filter(id=user_id, is_active=True).first()
    if not usuario:
        request.session.flush()
        return None, 'inactiva'

    # Renovar actividad y expiración en cada petición válida
    request.session['last_activity'] = ahora
    request.session.set_expiry(timeout_segundos)
    return usuario, 'ok'


def _get_usuario(request):
    """Helper interno: devuelve el Usuario activo de la sesión o None."""
    usuario, _ = _verificar_sesion_activa(request)
    return usuario


def _redirigir_login(request, motivo):
    """Muestra el mensaje apropiado según el motivo y redirige al login."""
    if motivo == 'expirada':
        minutos = getattr(settings, 'SESSION_COOKIE_AGE', 1800) // 60
        messages.warning(
            request,
            f'Tu sesión expiró por inactividad ({minutos} minutos). Iniciá sesión nuevamente.',
        )
    elif motivo == 'inactiva':
        messages.error(request, 'Tu cuenta está desactivada o no es válida. Contactá al administrador.')
    else:
        messages.warning(request, 'Necesitás iniciar sesión para acceder.')
    return redirect(reverse('panel:login'))


# ─── Sesión activa ────────────────────────────────────────────────────────────

def login_required_custom(view_func):
    """Redirige al login si no hay sesión activa o si expiró. Cualquier rol puede pasar."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Rol Administrador ────────────────────────────────────────────────────────

def admin_required(view_func):
    """Solo Administrador. Ej: gestión de usuarios, publicar contenido."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        if usuario.role != 'admin':
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Rol Secretaría Parlamentaria ────────────────────────────────────────────

def secretaria_required(view_func):
    """Solo Secretaría Parlamentaria."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        if usuario.role != 'secretaria':
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Rol Concejal ─────────────────────────────────────────────────────────────

def concejal_required(view_func):
    """Solo Concejal."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        if usuario.role != 'concejal':
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Combinados ───────────────────────────────────────────────────────────────

def admin_or_secretaria_required(view_func):
    """
    Admin + Secretaría Parlamentaria.
    Ej: crear/editar noticias y órdenes del día.
    La lógica de qué puede hacer cada uno (publicar o no) se maneja en la vista.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        if usuario.role not in ('admin', 'secretaria'):
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_or_concejal_required(view_func):
    """
    Admin + Concejal.
    Ej: ver órdenes del día pendientes de aprobación.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario, motivo = _verificar_sesion_activa(request)
        if not usuario:
            return _redirigir_login(request, motivo)
        if usuario.role not in ('admin', 'concejal'):
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper
