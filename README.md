# Sistema de Gestión de Resultados — base EVA 2

Base del equipo para integración local: identidad, catálogos mínimos, acceso por correo, CRUD de usuarios exclusivo de Administrador activo, Mi cuenta y recuperación de contraseña. Organización e Indicadores están integrados; Actividades conecta registro, evidencia protegida, revisión y corrección. La agenda (antes portal) incorpora tableros calculados y El Tubo de consulta con alcance por rol, con selector de tema claro u oscuro; no incorpora una agenda de escritura nueva. **No está preparada ni validada para producción.** EVA 2 sigue como propuesta pendiente de validación del profesor.

## Guías activas

- [Agenda integrada (antes portal)](docs/agenda-integrada.md): acceso por rol, cálculo, Tubo, tema claro/oscuro y controles deliberadamente ausentes.
- [Agenda: pantallas de trabajo con el diseño de Figma](docs/agenda-figma.md): perfil, registro, Mis actividades, El Tubo, tablero, ponderaciones, validación y vistas del Coordinador y el Administrador.
- [Usuarios de demostración](docs/usuarios-demo.md): cuentas por rol y cómo cargarlas en una base propia.
- [Historial de cambios de actividades](docs/historial-actividades.md): qué se registra, quién lo ve y cómo se alimenta (RF-036).
- [Arquitectura, datos y roles](docs/arquitectura.md): alcance implementado y propuesto, restricciones y permisos.
- [Desarrollo en equipo](docs/desarrollo.md): propietarios, tareas, servicios y migraciones.
- [Plan y evidencia de pruebas](docs/plan-pruebas.md) y [fichas académicas](docs/fichas-pruebas-cuentas.md).
- [Recuperación de contraseña y SMTP](docs/recuperacion-contrasena.md).
- [Archivo histórico EVA 2](docs/archivo/eva2/README-indice.md): snapshots, no instrucciones actuales.

## Windows PowerShell: entorno

Desde la raíz, con Python 3.12 disponible, preparar el entorno **solo si no existe**:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Usar directamente ese ejecutable evita cambiar políticas de activación. El manifiesto declara Django `>=6.1,<6.2`; la disponibilidad y reproducción se comprueban en cada entorno. Actividades requiere Pillow (declarado en `requirements.txt`) para validar imágenes JPG/PNG/WEBP de hasta 5 MB.

Definir en el proceso `DJANGO_DEBUG='1'`, `DJANGO_ALLOWED_HOSTS='localhost,127.0.0.1'` y una `DJANGO_SECRET_KEY` privada estable. Sin clave y con DEBUG activo se genera una efímera por proceso: reiniciar invalida sesiones; sin DEBUG, la clave es obligatoria. **No se cargan archivos `.env` automáticamente.** No publicar claves, SQLite, entornos ni credenciales.

## Base existente del equipo: solo iniciar

La base canónica local `db_equipo_demo.sqlite3` ya tenía migraciones hasta Cuentas `0003` y seis usuarios según la evidencia previa. Incluye los accesos ficticios `coordinador@example.com`, `delegado@example.com` y `funcionario@example.com`, con catálogos de demostración donde corresponde. Contraseñas por canal privado; identificadores no portables. Esto no afirma una nueva inspección de datos ni una prueba de navegador.

**No recrear cuentas, sobrescribir, preparar catálogos ni ejecutar `migrate` sobre esa base existente.** Con su clave privada y entorno configurados, comprobar que el archivo existe antes de iniciar:

```powershell
$env:DJANGO_DB_NAME = 'db_equipo_demo.sqlite3'
if (-not (Test-Path -LiteralPath $env:DJANGO_DB_NAME)) { throw 'Base local ausente: use el procedimiento de clon nuevo.' }
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir `http://127.0.0.1:8000/login/`. `DJANGO_DB_NAME` del proceso **siempre prevalece** sobre el predeterminado `db_equipo_demo.sqlite3`, incluso si una terminal conserva `:memory:`. Rutas relativas se resuelven desde la raíz del proyecto; valores vacíos y la ruta antigua `db.sqlite3` se rechazan. Detener Django antes de cambiar selección y reiniciarlo después.

## Clon nuevo: base propia, distinta y vacía

Git no distribuye SQLite ni cuentas. Detener la aplicación y ejecutar cada paso en la misma sesión; **detenerse ante cualquier fallo**. Nunca usar una base existente, compartida, canónica, `db.sqlite3` o `db_demo_sgr.sqlite3`. Este bloque genera una clave nueva; conservarla de forma privada para futuros reinicios, no regenerarla cada vez.

```powershell
$env:DJANGO_DB_NAME = Join-Path (Get-Location).Path 'db_practica_nueva.sqlite3'
if (Test-Path -LiteralPath $env:DJANGO_DB_NAME) { throw 'Seleccione otra ruta nueva; no reutilice una base existente.' }
$env:DJANGO_SECRET_KEY = (.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DJANGO_DEBUG = '1'
$env:DJANGO_ALLOWED_HOSTS = 'localhost,127.0.0.1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser --email administrador@example.com --first_name "Nombre" --last_name "Apellido" --rol Administrador
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

El asistente pide contraseña privada; no aceptar una débil. Mantener explícitamente la base propia también en sesiones futuras. Crear otras cuentas ficticias desde Usuarios con ese Administrador. Delegado exige delegación; Funcionario delegación y cargo. La preparación **optativa** de catálogos y sus límites están en [desarrollo](docs/desarrollo.md); no crea usuarios. Coordinador no tiene CRUD de Organización.

## Actividades: acceso por rol

Desde `/cuentas/inicio/`, Funcionario accede a **Registrar actividad** (`/actividades/nueva/`) y **Mis actividades** (`/actividades/mis/`). Delegado accede a **Validación** (`/actividades/validacion/`) e **Historial** (`/actividades/historial/`) de su delegación. Mi cuenta y salida por POST se conservan. Las fotos se sirven con autorización, no mediante un enlace público a media. Los enlaces nuevos conducen a `/agenda/`: perfil propio, tablero del Delegado y resúmenes globales sin identidades para Coordinador/Administrador. El Tubo muestra solo actividades propias o de la delegación según rol; los roles globales reciben conteos. Cumplimiento y semáforo se calculan sobre evidencia canónica aprobada. Delegado conserva asignación y pautas; Administrador, gestión de períodos. Los demás enlaces pendientes mantienen sus marcadores.

## Verificación aislada en memoria

En una terminal separada del servidor, sin `--keepdb` ni migraciones locales:

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
.\.venv\Scripts\python.exe manage.py test cuentas.tests organizacion --verbosity 1
.\.venv\Scripts\python.exe manage.py test actividades --verbosity 1
.\.venv\Scripts\python.exe manage.py test --verbosity 1
```

El ejecutor aplica migraciones a SQLite efímero; estos son comandos reproducibles, no resultados nuevos. HTTP de Django no demuestra navegador, MySQL o producción. SMTP usa consola por defecto y requiere configuración explícita para envío real. Expiración de sesiones, límites de intentos, recordar sesión y revisión de seguridad siguen pendientes; desactivar DEBUG no convierte esta base en un despliegue seguro.
