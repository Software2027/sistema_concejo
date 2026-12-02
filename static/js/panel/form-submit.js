(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {
        const form    = document.querySelector('form[method="post"]');
        const btnSave = form ? form.querySelector('button[type="submit"].btn-primary') : null;

        if (!form || !btnSave) return;

        // Guardar el texto original para restaurarlo si hay errores de validación HTML5
        const textoOriginal = btnSave.textContent.trim();

        form.addEventListener('submit', function () {
            // Si el formulario no pasa la validación nativa del navegador
            // el evento submit no llega aquí, así que es seguro bloquear.
            btnSave.disabled = true;
            btnSave.classList.add('btn--guardando');
            btnSave.innerHTML = '<span class="btn-spinner"></span> Guardando…';
        });

        // Seguridad: si el navegador vuelve a la página (back/bfcache)
        // restaurar el botón para evitar que quede bloqueado.
        window.addEventListener('pageshow', function (e) {
            if (e.persisted) {
                btnSave.disabled = false;
                btnSave.classList.remove('btn--guardando');
                btnSave.textContent = textoOriginal;
            }
        });
    });

})();