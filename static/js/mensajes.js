(function () {
    'use strict';

    const DURACION_MS = 4500;   // tiempo antes de que desaparezca solo
    const ANIMACION_MS = 350;   // duración del fade-out

    function cerrarMensaje(el) {
        if (el.classList.contains('saliendo')) return;
        el.classList.add('saliendo');
        setTimeout(function () {
            el.remove();
            limpiarContenedor();
        }, ANIMACION_MS);
    }

    function limpiarContenedor() {
        var cont = document.getElementById('djangoMessages');
        if (cont && cont.children.length === 0) cont.remove();
    }

    function iniciar() {
        var mensajes = document.querySelectorAll('.django-message');
        mensajes.forEach(function (msg) {
            // Botón de cierre manual
            var btn = msg.querySelector('.django-message__close');
            if (btn) {
                btn.addEventListener('click', function () {
                    cerrarMensaje(msg);
                });
            }

            // Auto-cierre
            setTimeout(function () {
                cerrarMensaje(msg);
            }, DURACION_MS);
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', iniciar);
    } else {
        iniciar();
    }
})();