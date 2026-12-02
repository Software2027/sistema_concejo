# Guía de Instalación Local — Sistema Concejo Deliberante de Malagueño

Esta guía explica paso a paso cómo instalar y ejecutar el proyecto en una máquina local de desarrollo (Windows / PowerShell).

---

## 1. Requisitos Previos

Antes de comenzar, asegurate de tener instalado:

- **Python 3.10 o superior** (verificá con `python --version`)
- **MySQL 8.0+** o **MariaDB** (por ejemplo mediante MySQL Server, XAMPP o Laragon)
- **Git**

---

## 2. Clonar el Repositorio

```powershell
git clone <URL_DEL_REPOSITORIO>
cd sistema_concejo
```

---

## 3. Crear y Activar el Entorno Virtual (`venv`)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> **Nota:** Si PowerShell bloquea la ejecución de scripts, ejecutá una sola vez:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

---

## 4. Instalar Dependencias

Con el entorno virtual activado:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

Dependencias principales incluidas: `Django 4.2.14`, `PyMySQL`, `Pillow` y `tzdata`.

---

## 5. Configurar la Base de Datos MySQL

1. Iniciá el servicio de MySQL (puerto por defecto `3306`).
2. Creá la base de datos `concejo_db` con codificación `utf8mb4`:

```sql
CREATE DATABASE concejo_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

3. Verificá los datos de conexión en `core/settings.py` (sección `DATABASES`):

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'concejo_db',
        'USER': 'root',
        'PASSWORD': '',
        'HOST': 'localhost',
        'PORT': '3306',
        ...
    }
}
```

> Si tu instalación local de MySQL usa otro usuario, contraseña o puerto, actualizalos en `core/settings.py` antes del siguiente paso.

---

## 6. Generar y Aplicar Migraciones

Como los archivos de migraciones están excluidos del repositorio (solo se conservan los `__init__.py`), debés generar las migraciones iniciales antes de migrar:

```powershell
python manage.py makemigrations panel ciudadano
python manage.py migrate
```

Para comprobar que todo quedó consistente:

```powershell
python manage.py check
```

---

## 7. Recursos Multimedia Opcionales (Video de Portada)

La carpeta `static/video/` no está versionada por peso del archivo. Para ver el video de fondo en la página de inicio:

1. Creá la carpeta `static/video/` si no existe.
2. Copiá el video institucional con el nombre `static/video/hero.mp4`.

> La carpeta `media/` se generará automáticamente cuando cargues fotos de concejales, imágenes de noticias o archivos PDF desde el panel.

---

## 8. Crear Usuarios Iniciales

### 8.1 Superusuario de Django Admin (`/admin/`)

```powershell
python manage.py createsuperuser
```

### 8.2 Usuarios del Panel Interno (`/panel/`)

El panel administrativo utiliza su propio modelo `panel.Usuario` (con roles `admin`, `secretaria` y `concejal`):

1. Levantá el servidor de desarrollo:
   ```powershell
   python manage.py runserver
   ```
2. Entrá a `http://127.0.0.1:8000/admin/` con el superusuario creado en el paso 8.1.
3. Ingresá a **Panel → Usuarios** y creá al menos un usuario con rol **Administrador** (`admin`), completando nombre de usuario, email y contraseña (se cifra automáticamente al guardar).
4. Accedé al panel del sistema en `http://127.0.0.1:8000/panel/login/` usando el **email** y contraseña de ese usuario.

---

## 9. URLs Locales Principales

| Sección | URL local |
| --- | --- |
| Portal público (Inicio) | `http://127.0.0.1:8000/` |
| Concejales | `http://127.0.0.1:8000/ciudadano/concejales/` |
| Noticias | `http://127.0.0.1:8000/ciudadano/noticias/` |
| Órdenes del Día | `http://127.0.0.1:8000/ciudadano/ordenes-dia/` |
| Audiencias Públicas | `http://127.0.0.1:8000/ciudadano/audiencias/` |
| Contacto | `http://127.0.0.1:8000/ciudadano/contacto/` |
| Panel de Administración (Login) | `http://127.0.0.1:8000/panel/login/` |
| Django Admin | `http://127.0.0.1:8000/admin/` |

---

## 10. Resolución de Problemas Frecuentes

- **Error de conexión a MySQL (`Can't connect to MySQL server`):** verificá que el servicio MySQL esté iniciado y que `HOST`, `PORT`, `USER` y `PASSWORD` en `core/settings.py` coincidan con tu entorno local.
- **Error de codificación al guardar textos con caracteres especiales:** asegurate de que `concejo_db` haya sido creada con `CHARACTER SET utf8mb4`.
- **No se ven archivos subidos en `media/`:** verificá que `DEBUG = True` esté activo en `core/settings.py` (en desarrollo Django sirve `/media/` automáticamente).
