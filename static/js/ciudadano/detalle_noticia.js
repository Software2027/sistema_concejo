// JavaScript para el detalle de noticia
document.addEventListener('DOMContentLoaded', function () {

    const url   = encodeURIComponent(window.location.href);
    const titulo = encodeURIComponent(
        (document.querySelector('.hero-titulo') || {}).textContent || ''
    );

    const redes = {
        facebook:  `https://www.facebook.com/sharer/sharer.php?u=${url}`,
        twitter:   `https://twitter.com/intent/tweet?text=${titulo}&url=${url}`,
        whatsapp:  `https://wa.me/?text=${titulo}%20${url}`,
        telegram:  `https://t.me/share/url?url=${url}&text=${titulo}`,
        linkedin:  `https://www.linkedin.com/sharing/share-offsite/?url=${url}`,
    };

    document.querySelectorAll('.red-social').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            var red = Object.keys(redes).find(function (r) {
                return btn.classList.contains(r);
            });
            if (red) window.open(redes[red], '_blank', 'width=600,height=400');
        });
    });

});