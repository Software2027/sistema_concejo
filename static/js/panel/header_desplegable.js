// header_desplegable.js - VERSIÓN COMPLETA Y CORREGIDA

$(document).ready(function() {
    console.log('✅ Header JS cargado correctamente');
    
    // ===== ELEMENTOS DEL DOM =====
    const $sidebar = $('#panelSidebar');
    const $toggle = $('#sidebarToggle');
    const $overlay = $('#sidebarOverlay');
    const $userMenu = $('#userMenuToggle');
    const $userDropdown = $('#userDropdown');
    const $window = $(window);
    
    // Verificar que los elementos existen
    console.log('Elementos encontrados:', {
        sidebar: $sidebar.length > 0,
        toggle: $toggle.length > 0,
        overlay: $overlay.length > 0,
        userMenu: $userMenu.length > 0,
        userDropdown: $userDropdown.length > 0
    });
    
    // ===== FUNCIONALIDAD DEL SIDEBAR =====
    let isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    
    function initSidebar() {
        if ($window.width() > 768) {
            if (isCollapsed) {
                $sidebar.addClass('collapsed');
            } else {
                $sidebar.removeClass('collapsed');
            }
        } else {
            $sidebar.removeClass('collapsed');
        }
    }
    
    function toggleSidebar() {
        if ($window.width() > 768) {
            // Desktop: colapsar/expandir
            isCollapsed = !isCollapsed;
            localStorage.setItem('sidebarCollapsed', isCollapsed);
            $sidebar.toggleClass('collapsed', isCollapsed);
            console.log('Sidebar colapsado:', isCollapsed);
        } else {
            // Mobile: mostrar/ocultar
            $sidebar.toggleClass('active');
            $overlay.toggleClass('active');
            $('body').toggleClass('overflow-hidden');
            console.log('Sidebar mobile toggled');
        }
    }
    
    // Evento del toggle
    $toggle.on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        toggleSidebar();
    });
    
    // Cerrar sidebar con overlay
    $overlay.on('click', function() {
        $sidebar.removeClass('active');
        $overlay.removeClass('active');
        $('body').removeClass('overflow-hidden');
    });
    
    // ===== FUNCIONALIDAD DEL DROPDOWN DE USUARIO =====
    if ($userMenu.length > 0 && $userDropdown.length > 0) {
        // Abrir/cerrar dropdown al hacer click en el usuario
        $userMenu.on('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            console.log('🖱️ Click en menú usuario');
            
            $userDropdown.toggleClass('show');
            console.log('Dropdown toggled, show:', $userDropdown.hasClass('show'));
        });
        
        // Cerrar dropdown al hacer click fuera
        $(document).on('click', function(e) {
            if (!$userMenu.is(e.target) && !$userMenu.has(e.target).length && 
                !$userDropdown.is(e.target) && !$userDropdown.has(e.target).length) {
                
                if ($userDropdown.hasClass('show')) {
                    console.log('Cerrando dropdown (click fuera)');
                    $userDropdown.removeClass('show');
                }
            }
        });
        
        // Evitar que clicks dentro del dropdown lo cierren
        $userDropdown.on('click', function(e) {
            e.stopPropagation();
        });
        
        // Verificar que los enlaces funcionan
        $userDropdown.find('a').on('click', function(e) {
            const href = $(this).attr('href');
            console.log('🔗 Navegando a:', href);
            // El enlace funcionará normalmente
        });
    } else {
        console.error('❌ No se encontraron los elementos del dropdown');
    }
    
    // ===== RESIZE HANDLER =====
    let resizeTimer;
    $window.on('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(function() {
            console.log('Ventana redimensionada');
            
            if ($window.width() > 768) {
                // Desktop
                $sidebar.removeClass('active');
                $overlay.removeClass('active');
                $('body').removeClass('overflow-hidden');
                initSidebar();
            } else {
                // Mobile
                $sidebar.removeClass('collapsed');
            }
            
            // Cerrar dropdown al redimensionar
            $userDropdown.removeClass('show');
        }, 250);
    });
    
    // ===== INICIALIZACIÓN =====
    initSidebar();
    console.log('✅ Inicialización completa');
});