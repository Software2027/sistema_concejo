/**
 * mensajes.js — Filtrado y UX del listado de mensajes
 * Panel - Concejo Deliberante de Malagueño
 */

document.addEventListener('DOMContentLoaded', function () {

    /* ── Referencias ── */
    const form          = document.querySelector('.filtros-form');
    const searchInput   = document.querySelector('.search-input');
    const selectEstado  = document.querySelector('.select-estado');

    /* ══════════════════════════════════════════
       1. Envío automático al cambiar el select
       ══════════════════════════════════════════ */
    if (selectEstado) {
        selectEstado.addEventListener('change', function () {
            form.submit();
        });
    }

    /* ══════════════════════════════════════════
       2. Botón ✕ para limpiar el campo de texto
       ══════════════════════════════════════════ */
    if (searchInput) {
        // Crear botón limpiar
        const clearBtn = document.createElement('button');
        clearBtn.type = 'button';
        clearBtn.className = 'search-clear-btn';
        clearBtn.innerHTML = '<i class="fas fa-times"></i>';
        clearBtn.title = 'Limpiar búsqueda';
        clearBtn.style.display = searchInput.value.trim() ? 'flex' : 'none';

        searchInput.parentNode.appendChild(clearBtn);

        // Mostrar/ocultar según contenido
        searchInput.addEventListener('input', function () {
            clearBtn.style.display = this.value.trim() ? 'flex' : 'none';
        });

        // Al hacer clic: limpiar y enviar
        clearBtn.addEventListener('click', function () {
            searchInput.value = '';
            clearBtn.style.display = 'none';
            form.submit();
        });
    }

    /* ══════════════════════════════════════════
       3. Evitar enviar ?q= vacío
       ══════════════════════════════════════════ */
    if (form) {
        form.addEventListener('submit', function (e) {
            if (searchInput && searchInput.value.trim() === '') {
                searchInput.removeAttribute('name');
                // Lo restauramos por si el usuario hace back
                setTimeout(() => searchInput.setAttribute('name', 'q'), 100);
            }
        });
    }

    /* ══════════════════════════════════════════
       4. Marcar como leído con feedback visual
          (sin recargar si la respuesta es AJAX)
       ══════════════════════════════════════════ */
    document.querySelectorAll('.form-marcar').forEach(function (marcarForm) {
        marcarForm.addEventListener('submit', function (e) {
            e.preventDefault();

            const btn  = marcarForm.querySelector('.btn-accion');
            const card = marcarForm.closest('.mensaje-card');
            const url  = marcarForm.action;
            const csrf = marcarForm.querySelector('[name=csrfmiddlewaretoken]').value;

            fetch(url, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrf,
                    'X-Requested-With': 'XMLHttpRequest',
                },
            })
            .then(res => res.json())
            .then(data => {
                if (!data.success) return;

                const esLeido = data.leido;

                // Actualizar clases de la tarjeta
                card.classList.toggle('no-leido', !esLeido);

                // Actualizar indicador lateral
                const indicador = card.querySelector('.mensaje-indicador');
                if (indicador) indicador.classList.toggle('no-leido', !esLeido);

                // Actualizar botón
                btn.classList.toggle('marcar-leido',    !esLeido);
                btn.classList.toggle('marcar-no-leido',  esLeido);
                btn.title = esLeido ? 'Marcar como no leído' : 'Marcar como leído';
                btn.innerHTML = esLeido
                    ? '<i class="fas fa-envelope"></i>'
                    : '<i class="fas fa-envelope-open"></i>';

                // Actualizar estado textual en el footer
                const estadoEl = card.querySelector('.mensaje-estado');
                if (estadoEl) {
                    estadoEl.innerHTML = esLeido
                        ? '<span class="estado-leido"><i class="fas fa-check-circle"></i> Leído</span>'
                        : '<span class="estado-no-leido"><i class="fas fa-circle"></i> No leído</span>';
                }

                // Actualizar badge global de no leídos
                actualizarBadge(esLeido ? -1 : 1);
            })
            .catch(() => {
                // Fallback: submit normal si AJAX falla
                marcarForm.submit();
            });
        });
    });

    /* ── Helper: actualiza el badge "X no leídos" del header ── */
    function actualizarBadge(delta) {
        const badge = document.querySelector('.badge');
        if (!badge) return;

        const actual  = parseInt(badge.textContent) || 0;
        const nuevo   = Math.max(0, actual + delta);
        badge.textContent = nuevo + ' no leídos';

        badge.className = 'badge ' + (nuevo > 0 ? 'badge-warning' : 'badge-success');
    }

});