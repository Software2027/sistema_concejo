// Archivo: static/js/panel/lista_concejales.js
// Funcionalidad con modal de confirmación

document.addEventListener('DOMContentLoaded', function() {
    // Elementos del modal
    const modal = document.getElementById('deleteModal');
    const deleteForm = document.getElementById('deleteForm');
    const concejalNombreSpan = document.getElementById('concejalNombre');
    const cancelBtn = document.getElementById('cancelDelete');
    
    // Botones de eliminar
    const deleteButtons = document.querySelectorAll('.btn-delete');
    
    // Abrir modal al hacer clic en eliminar
    deleteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            
            const concejalId = this.dataset.id;
            const concejalNombre = this.dataset.nombre;
            
            // Actualizar el modal con los datos del concejal
            concejalNombreSpan.textContent = concejalNombre;
            
            // Actualizar la acción del formulario
            deleteForm.action = `/panel/concejales/${concejalId}/eliminar/`;
            
            // Mostrar el modal
            modal.style.display = 'block';
        });
    });
    
    // Cerrar modal al hacer clic en cancelar
    if (cancelBtn) {
        cancelBtn.addEventListener('click', function() {
            modal.style.display = 'none';
        });
    }
    
    // Cerrar modal al hacer clic fuera del contenido
    window.addEventListener('click', function(event) {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
    
    // Cerrar modal con tecla Escape
    document.addEventListener('keydown', function(event) {
        if (event.key === 'Escape' && modal.style.display === 'block') {
            modal.style.display = 'none';
        }
    });

    // ============================================
    // FILTROS (se mantiene igual que antes)
    // ============================================
    const btnFiltrar = document.getElementById('btnFiltrar');
    const filterActive = document.getElementById('filterActive');
    const filterCargo = document.getElementById('filterCargo');
    const tableRows = document.querySelectorAll('.concejal-row');

    function aplicarFiltros() {
        const activeFilter = filterActive.value;
        const cargoFilter = filterCargo.value;

        let visibleCount = 0;

        tableRows.forEach(row => {
            const cargo = row.dataset.cargo || '';
            const activo = row.dataset.activo === 'true';

            // Filtro por estado
            let matchesActive = true;
            if (activeFilter === 'activos') {
                matchesActive = activo;
            } else if (activeFilter === 'inactivos') {
                matchesActive = !activo;
            }

            // Filtro por cargo
            const matchesCargo = cargoFilter === 'todos' || cargo === cargoFilter;

            if (matchesActive && matchesCargo) {
                row.style.display = '';
                visibleCount++;
            } else {
                row.style.display = 'none';
            }
        });

        // Mostrar mensaje si no hay resultados
        const emptyState = document.querySelector('.empty-table');
        
        if (visibleCount === 0 && !emptyState) {
            let noResultsRow = document.getElementById('no-results-row');
            const parentTbody = document.querySelector('tbody');
            
            if (!noResultsRow && parentTbody) {
                noResultsRow = document.createElement('tr');
                noResultsRow.id = 'no-results-row';
                noResultsRow.innerHTML = `
                    <td colspan="6" class="empty-table">
                        <div class="empty-state">
                            <i class="fas fa-filter fa-4x"></i>
                            <h3>No se encontraron resultados</h3>
                            <p>No hay concejales que coincidan con los filtros seleccionados</p>
                        </div>
                    </td>
                `;
                parentTbody.appendChild(noResultsRow);
            } else if (noResultsRow) {
                noResultsRow.style.display = '';
            }
        } else {
            const noResultsRow = document.getElementById('no-results-row');
            if (noResultsRow) {
                noResultsRow.style.display = 'none';
            }
        }
    }
 
    // Event listener para el botón filtrar
    if (btnFiltrar) {
        btnFiltrar.addEventListener('click', aplicarFiltros);
    }
});