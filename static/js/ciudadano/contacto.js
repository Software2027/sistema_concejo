// static/js/ciudadano/contacto.js
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('contacto-form');
    const btnEnviar = document.getElementById('btn-enviar');
    
    if (!form) return;
    
    // Validación visual en tiempo real (solo para feedback inmediato)
    // Las validaciones reales están en forms.py
    const campos = {
        nombre: document.getElementById('id_nombre'),
        email: document.getElementById('id_email'),
        telefono: document.getElementById('id_telefono'),
        asunto: document.getElementById('id_asunto'),
        mensaje: document.getElementById('id_mensaje')
    };
    
    // Formato de teléfono (solo visual)
    if (campos.telefono) {
        campos.telefono.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            
            if (value.length > 0) {
                // Formato: (03541) 40-0000
                if (value.length <= 4) {
                    value = value;
                } else if (value.length <= 6) {
                    value = value.slice(0, 4) + '-' + value.slice(4);
                } else {
                    value = '(' + value.slice(0, 5) + ') ' + value.slice(5, 7) + '-' + value.slice(7, 11);
                }
                
                e.target.value = value;
            }
        });
    }
    
    // Envío del formulario con AJAX
    form.addEventListener('submit', function(e) {
        // Solo usar AJAX si el formulario es válido (las validaciones de HTML5)
        if (!form.checkValidity()) {
            return; // Dejar que el navegador muestre las validaciones HTML5
        }
        
        e.preventDefault();
        
        // Deshabilitar botón y mostrar loader
        btnEnviar.disabled = true;
        const originalText = btnEnviar.innerHTML;
        btnEnviar.innerHTML = '<span class="loader"></span> Enviando...';
        
        // Enviar con AJAX
        fetch(form.action, {
            method: 'POST',
            body: new FormData(form),
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            // Remover alertas anteriores
            document.querySelectorAll('.alert').forEach(el => el.remove());
            
            if (data.success) {
                // Limpiar formulario
                form.reset();
                
                // Mostrar mensaje de éxito
                const alertSuccess = document.createElement('div');
                alertSuccess.className = 'alert alert-success';
                alertSuccess.textContent = data.message;
                form.insertBefore(alertSuccess, form.firstChild);
                
                // Hacer scroll al mensaje
                alertSuccess.scrollIntoView({ behavior: 'smooth', block: 'center' });
            } else {
                // Mostrar errores del servidor (de forms.py)
                if (data.errors) {
                    Object.keys(data.errors).forEach(key => {
                        const campo = document.getElementById(`id_${key}`);
                        if (campo) {
                            // Marcar campo como error
                            campo.classList.add('error');
                            
                            // Crear o actualizar mensaje de error
                            let errorDiv = campo.closest('.form-grupo').querySelector('.form-error');
                            if (!errorDiv) {
                                errorDiv = document.createElement('div');
                                errorDiv.className = 'form-error';
                                campo.closest('.form-grupo').appendChild(errorDiv);
                            }
                            errorDiv.textContent = data.errors[key][0];
                        }
                    });
                }
                
                // Mostrar mensaje de error general
                const alertError = document.createElement('div');
                alertError.className = 'alert alert-error';
                alertError.textContent = data.message || 'Error al enviar el mensaje. Por favor, intentá de nuevo.';
                form.insertBefore(alertError, form.firstChild);
                
                // Hacer scroll al error
                alertError.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        })
        .catch(error => {
            console.error('Error:', error);
            
            // Remover alertas anteriores
            document.querySelectorAll('.alert').forEach(el => el.remove());
            
            const alertError = document.createElement('div');
            alertError.className = 'alert alert-error';
            alertError.textContent = 'Error de conexión. Por favor, intentá de nuevo.';
            form.insertBefore(alertError, form.firstChild);
        })
        .finally(() => {
            // Restaurar botón después de 2 segundos
            setTimeout(() => {
                btnEnviar.disabled = false;
                btnEnviar.innerHTML = originalText;
            }, 2000);
            
            // Remover alerta después de 5 segundos
            setTimeout(() => {
                document.querySelectorAll('.alert').forEach(el => {
                    el.style.transition = 'opacity 0.5s';
                    el.style.opacity = '0';
                    setTimeout(() => el.remove(), 500);
                });
            }, 5000);
        });
    });
    
    // Limpiar errores cuando el usuario empieza a escribir
    Object.keys(campos).forEach(key => {
        const campo = campos[key];
        if (campo) {
            campo.addEventListener('input', function() {
                this.classList.remove('error');
                const errorDiv = this.closest('.form-grupo').querySelector('.form-error');
                if (errorDiv) {
                    errorDiv.remove();
                }
            });
        }
    });
});