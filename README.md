# Sistema de Gestión de Resultados — base EVA 2

Base de estructura preparada por Joaquín para el trabajo del equipo. Las pantallas son maquetas no funcionales: no hay CRUD de negocio, autenticación propia ni permisos implementados. El alcance es una **propuesta del equipo pendiente de validación del profesor**.

## Lectura inicial

1. Revisar [alcance EVA 2](docs/alcance-eva2.md) y [diccionario de datos](docs/diccionario-datos.md).
2. Acordar [roles y permisos](docs/roles-permisos.md) y el contrato de identidad antes de migrar.
3. Asignar responsables en [trabajo del equipo](docs/trabajo-equipo.md).
4. Registrar evidencia con el [plan de pruebas](docs/plan-pruebas.md).

Estos Markdown son la fuente versionable. Los dos DOCX originales no son necesarios dentro del repositorio ni deben copiarse para completar esta base.

## Preparación local: Windows PowerShell

Ejecutar desde la raíz del proyecto. No ejecutar migraciones todavía.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = (python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DJANGO_DEBUG = "1"
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1"
python manage.py check
python manage.py test --verbosity 1
python manage.py runserver
```

Si PowerShell bloquea la activación, utilizar `.\.venv\Scripts\python.exe` en lugar de `python`. No es necesario cambiar políticas globales.

`.env.example` describe variables leídas desde el entorno; **no se carga automáticamente**. No se incorpora `python-dotenv`.

`DJANGO_DEBUG` vale `1` por defecto y solo ese valor activa DEBUG. Sin `DJANGO_SECRET_KEY` y con DEBUG activo se genera una clave efímera por proceso; cambia al reiniciar y no sirve para sesiones persistentes. Con DEBUG desactivado, una clave ausente o vacía impide iniciar. `DJANGO_ALLOWED_HOSTS` acepta nombres separados por comas y omite entradas vacías; por defecto permite `localhost,127.0.0.1`.

## Versiones y navegación

- Línea base observada por la sesión principal: Python 3.12.8 y Django 6.1; no se instalaron paquetes durante la preparación.
- El manifiesto conserva `Django>=6.1,<6.2`. La documentación oficial 6.1 declara Python 3.12–3.14; recomienda la última revisión de cada serie. La reproducción exacta y disponibilidad del paquete deben comprobarse en cada entorno; no se afirma compatibilidad probada con otras revisiones.
- Contrato conectado del esqueleto: portada pública `/` y maqueta `/login/`, nombre `cuentas:login`. El formulario está deshabilitado y la vista solo acepta GET/HEAD; un POST con CSRF válido devuelve 405, y el middleware puede rechazar antes con 403 si falta CSRF.
- Los demás menús son marcadores pendientes; no prueban módulos operativos. El administrador de Django no sustituye un CRUD de negocio.
- SQLite se conserva exclusivamente como base local de desarrollo. No se define una base de producción. `MAILERS` conserva el backend de consola de Django 6.1; no envía correo real.

## Límites de seguridad

No publicar claves, `.env`, SQLite, entornos ni cachés. Usar una clave local nueva y nunca copiar la clave del código original. Se retiró la clave incrustada; no desplegar esta maqueta en producción ni introducir credenciales reales. Desactivar DEBUG y definir una clave no convierte esta base en un despliegue seguro: faltan configuración de producción y revisión de seguridad.

Referencia: [documentación oficial Django 6.1](https://docs.djangoproject.com/en/6.1/), consultada para pruebas, configuración y compatibilidad; el manifiesto no constituye evidencia de instalación.
