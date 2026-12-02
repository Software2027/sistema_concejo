document.addEventListener('DOMContentLoaded', function () {

    /* ══════════════════════════════════════════
       1. Barras de estadísticas animadas
          Lee data-width en vez de style.width
       ══════════════════════════════════════════ */
    document.querySelectorAll('.stat-bar-fill[data-width]').forEach(function (bar) {
        var target = bar.getAttribute('data-width') + '%';
        // Doble rAF para garantizar que el browser pinte el 0% antes de animar
        requestAnimationFrame(function () {
            requestAnimationFrame(function () {
                bar.style.width = target;
            });
        });
    });

    /* ══════════════════════════════════════════
       2. Tabs de Actividad Reciente
       ══════════════════════════════════════════ */
    document.querySelectorAll('.tab-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var tabName = this.dataset.tab;

            // Desactivar botones
            this.closest('.card-header')
                .querySelectorAll('.tab-btn')
                .forEach(function (b) { b.classList.remove('active'); });

            // Ocultar todos los panes (por style directo, no por clase)
            document.querySelectorAll('.tab-pane')
                .forEach(function (p) { p.style.display = 'none'; });

            // Activar el seleccionado
            this.classList.add('active');
            var pane = document.getElementById('tab-' + tabName);
            if (pane) pane.style.display = 'block';

            // Actualizar link del footer
            ['noticias', 'ordenes', 'mensajes'].forEach(function (t) {
                var el = document.getElementById('footer-link-' + t);
                if (el) el.style.display = (t === tabName) ? 'inline' : 'none';
            });
        });
    });

    /* ══════════════════════════════════════════
       3. Fade-in de métricas al cargar
       ══════════════════════════════════════════ */
    if ('IntersectionObserver' in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.15 });

        document.querySelectorAll('.metric-card').forEach(function (card) {
            card.style.opacity = '0';
            card.style.transform = 'translateY(12px)';
            card.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            observer.observe(card);
        });
    }

});