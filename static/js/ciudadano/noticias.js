/**
 * noticias.js — Filtrado por palabra clave
 * Ciudadano - Concejo Deliberante de Malagueño
 */

document.addEventListener('DOMContentLoaded', function () {

    const form        = document.querySelector('.filtros-form');
    const input       = document.querySelector('.busqueda-input');
    const btn         = document.querySelector('.busqueda-btn');
    const grid        = document.querySelector('.noticias-grid');
    const paginacion  = document.querySelector('.paginacion-wrapper');

    if (!form || !input) return;

    /* ── 1. Botón ✕ para limpiar ─────────────────── */
    const clearBtn = document.createElement('button');
    clearBtn.type      = 'button';
    clearBtn.className = 'limpiar-btn';
    clearBtn.innerHTML = '<i class="fas fa-times"></i>';
    clearBtn.title     = 'Limpiar búsqueda';
    clearBtn.style.display = input.value.trim() ? 'flex' : 'none';
    input.parentNode.appendChild(clearBtn);

    input.addEventListener('input', function () {
        clearBtn.style.display = this.value.trim() ? 'flex' : 'none';
    });

    clearBtn.addEventListener('click', function () {
        input.value = '';
        clearBtn.style.display = 'none';
        window.location.href = form.action;
    });

    /* ── 2. Evitar enviar ?q= vacío ─────────────── */
    form.addEventListener('submit', function (e) {
        if (input.value.trim() === '') {
            e.preventDefault();
            window.location.href = form.action;
        }
    });

    /* ── 3. Debounce — envía sólo cuando el usuario
            deja de escribir por 500ms ────────────── */
    var debounceTimer;

    input.addEventListener('input', function () {
        clearTimeout(debounceTimer);
        const q = this.value.trim();

        // Estado visual: buscando...
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        btn.disabled  = true;

        debounceTimer = setTimeout(function () {
            btn.innerHTML = '<i class="fas fa-search"></i>';
            btn.disabled  = false;

            // Solo hacer submit si hay texto o si había texto antes (para limpiar)
            const params   = new URLSearchParams(window.location.search);
            const anterior = params.get('q') || '';

            if (q !== anterior) {
                form.submit();
            }
        }, 500);
    });

    /* ── 4. Resaltar términos buscados en los títulos
            y resúmenes ya renderizados por Django ── */
    const q = input.value.trim();
    if (q && grid) {
        const terminos = q.toLowerCase().split(/\s+/).filter(Boolean);

        grid.querySelectorAll('.noticia-titulo, .noticia-resumen').forEach(function (el) {
            resaltarTexto(el, terminos);
        });
    }

    /* ── 5. Contador de resultados ───────────────── */
    if (q && grid) {
        const total   = grid.querySelectorAll('.noticia-card').length;
        const wrapper = document.querySelector('.filtros-wrapper');
        if (wrapper) {
            const contador = document.createElement('div');
            contador.className   = 'resultado-contador';
            contador.innerHTML   =
                total > 0
                ? `<i class="fas fa-check-circle"></i> ${total} resultado${total !== 1 ? 's' : ''} para <strong>"${escapeHtml(q)}"</strong>`
                : `<i class="fas fa-exclamation-circle"></i> Sin resultados para <strong>"${escapeHtml(q)}"</strong>`;
            // Insertar debajo del form
            wrapper.parentNode.insertBefore(contador, wrapper.nextSibling);
        }
    }

    /* ── Helpers ─────────────────────────────────── */
    function resaltarTexto(elemento, terminos) {
        // Sólo nodos de texto directos para no romper el HTML
        elemento.childNodes.forEach(function (nodo) {
            if (nodo.nodeType !== Node.TEXT_NODE || !nodo.textContent.trim()) return;

            var html = escapeHtml(nodo.textContent);
            terminos.forEach(function (t) {
                var regex = new RegExp('(' + escapeRegex(t) + ')', 'gi');
                html = html.replace(regex, '<mark class="busqueda-highlight">$1</mark>');
            });

            var span = document.createElement('span');
            span.innerHTML = html;
            nodo.parentNode.replaceChild(span, nodo);
        });
    }

    function escapeHtml(text) {
        return text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function escapeRegex(text) {
        return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }

});