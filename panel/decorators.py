from functools import wraps
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from .models import Usuario


def _get_usuario(request):
    """Helper interno: devuelve el Usuario de la sesión o None"""
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    return Usuario.objects.filter(id=user_id).first()
 

# ─── Sesión activa ────────────────────────────────────────────────────────────

def login_required_custom(view_func):
    """Redirige al login si no hay sesión activa. Cualquier rol puede pasar."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
        return view_func(request, *args, **kwargs)
    return wrapper


# ─── Rol Administrador ────────────────────────────────────────────────────────

def admin_required(view_func):
    """Solo Administrador. Ej: gestión de usuarios, publicar contenido."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario = _get_usuario(request)
        if not usuario:
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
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
        usuario = _get_usuario(request)
        if not usuario:
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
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
        usuario = _get_usuario(request)
        if not usuario:
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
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
        usuario = _get_usuario(request)
        if not usuario:
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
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
        usuario = _get_usuario(request)
        if not usuario:
            messages.warning(request, 'Necesitás iniciar sesión para acceder.')
            return redirect(reverse('panel:login'))
        if usuario.role not in ('admin', 'concejal'):
            messages.error(request, 'No tenés permisos para acceder a esta sección.')
            return redirect(reverse('panel:dashboard'))
        return view_func(request, *args, **kwargs)
    return wrapper