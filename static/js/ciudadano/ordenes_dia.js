// JavaScript para la página de órdenes del día
document.addEventListener('DOMContentLoaded', function() {
    console.log('Página de órdenes del día cargada');
    
    // Filtros de año y mes
    const anioSelect = document.getElementById('anio');
    const mesSelect = document.getElementById('mes');
    const searchInput = document.querySelector('.busqueda-input');
    
    if (anioSelect) {
        anioSelect.addEventListener('change', filtrarOrdenes);
    }
    
    if (mesSelect) {
        mesSelect.addEventListener('change', filtrarOrdenes);
    }
    
    if (searchInput) {
        searchInput.addEventListener('input', debounce(filtrarOrdenes, 300));
    }
    
    function filtrarOrdenes() {
        console.log('Filtrando órdenes...');
        // Aquí iría la lógica de filtrado
    }
    
    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
});