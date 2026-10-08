# Sistema de Gestión de Resultados — base EVA 2

Base de estructura preparada por Joaquín para el trabajo del equipo. La identidad y sus catálogos mínimos tienen modelos, validación y migraciones iniciales; las pantallas siguen siendo maquetas: no hay CRUD de negocio, login funcional ni permisos por operación. El alcance EVA 2 es una **propuesta del equipo pendiente de validación del profesor**.

## Lectura inicial

1. Revisar [alcance EVA 2](docs/alcance-eva2.md) y [diccionario de datos](docs/diccionario-datos.md).
2. Revisar el contrato de identidad implementado y acordar [roles y permisos](docs/roles-permisos.md) por operación.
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
$env:DJANGO_DB_NAME = ':memory:'
python manage.py check
python manage.py test --verbosity 1
```

Si PowerShell bloquea la activación, utilizar `.\.venv\Scripts\python.exe` en lugar de `python`. No es necesario cambiar políticas globales.

`.env.example` describe variables leídas desde el entorno; **no se carga automáticamente**. No se incorpora `python-dotenv`.

`DJANGO_DEBUG` vale `1` por defecto y solo ese valor activa DEBUG. Sin `DJANGO_SECRET_KEY` y con DEBUG activo se genera una clave efímera por proceso; cambia al reiniciar y no sirve para sesiones persistentes. Con DEBUG desactivado, una clave ausente o vacía impide iniciar. `DJANGO_ALLOWED_HOSTS` acepta nombres separados por comas y omite entradas vacías; por defecto permite `localhost,127.0.0.1`.

### Aislamiento de la base de identidad

`DJANGO_DB_NAME` selecciona una base nueva; por defecto es `db_identidad.sqlite3` en la raíz del proyecto. Las rutas relativas se resuelven desde esa raíz. La configuración rechaza la ruta de `db.sqlite3` anterior: no inspeccionarla ni ejecutar migraciones sobre ella.

Las pruebas usan SQLite en memoria mediante `DATABASES['default']['TEST']['NAME']`. Para aislar también la conexión de desarrollo durante cualquier comando de verificación, definir explícitamente el entorno en cada ejecución:

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
python manage.py test cuentas organizacion --verbosity 1
```

No usar `--keepdb` ni ejecutar `migrate` sobre datos locales. Las migraciones nuevas se generan con conexión en memoria; el ejecutor de pruebas las aplica únicamente a su base efímera. No se ha aplicado la nueva identidad a ninguna base local.

### Identidad implementada y límites

- `AUTH_USER_MODEL = 'cuentas.Usuario'`: `AbstractUser` sin `username`, con correo obligatorio y único como `USERNAME_FIELD`; nombres y apellidos obligatorios de hasta 150 caracteres.
- Correo: `strip().lower()` sobre la dirección completa antes de validarla, hasta 254 caracteres. Se usa la sintaxis aceptada por `EmailValidator` de Django; no se incorpora soporte SMTPUTF8 para partes locales como `ána`.
- Rol explícito y único: Superadmin, Coordinador, Delegado o Funcionario. Delegado requiere delegación; Funcionario requiere delegación y cargo. Cargo y delegación son catálogos compartidos con nombre obligatorio, sin unicidad de nombre presumida.
- `create_user` rechaza banderas privilegiadas y booleanos ambiguos. `create_superuser` exige banderas técnicas verdaderas y un rol válido explícito: no lo convierte automáticamente en Superadmin. Ambos validan la contraseña con Django antes de almacenar su hash.
- `REQUIRED_FIELDS` solicita nombres, apellidos y rol para la integración técnica. Las FK siguen siendo condicionales: un alta técnica de Delegado o Funcionario también debe proporcionarlas; el asistente estándar no las solicita automáticamente.
- `save` y `full_clean` comparten las reglas; los guardados parciales validan el estado que realmente se persistiría. `bulk_create`, `QuerySet.update` y SQL directo no ejecutan estos métodos.
- La base comprueba el rol permitido y la presencia de las FK condicionadas; también protege correo exacto y `Lower(email)` en el SQLite probado. SQLite `lower` no reproduce todo el comportamiento Unicode de Python: no se promete canonicalización ni unicidad Unicode completa para escrituras que omiten la validación.
- Las FK de Usuario a catálogos usan `PROTECT`. Un usuario sin referencias protegidas puede eliminarse; no existen tablas nuevas de historial ni garantía universal de protección de futuras referencias.

`is_active=False` puede persistirse, pero esta unidad no demuestra denegación de acceso HTTP ni revocación de sesiones. Las banderas `is_staff` y `is_superuser` son mecanismos técnicos de Django, no pruebas de autorización de negocio. Login, sesiones, CRUD y permisos por operación quedan pendientes.

## Versiones y navegación

- Línea base observada por la sesión principal: Python 3.12.8 y Django 6.1; no se instalaron paquetes durante la preparación.
- El manifiesto conserva `Django>=6.1,<6.2`. La documentación oficial 6.1 declara Python 3.12–3.14; recomienda la última revisión de cada serie. La reproducción exacta y disponibilidad del paquete deben comprobarse en cada entorno; no se afirma compatibilidad probada con otras revisiones.
- Contrato conectado del esqueleto: portada pública `/` y maqueta `/login/`, nombre `cuentas:login`. El formulario está deshabilitado y la vista solo acepta GET/HEAD; un POST con CSRF válido devuelve 405, y el middleware puede rechazar antes con 403 si falta CSRF.
- Los demás menús son marcadores pendientes; no prueban módulos operativos. El administrador de Django no sustituye un CRUD de negocio.
- SQLite se conserva exclusivamente como base local de desarrollo. No se define una base de producción. `MAILERS` conserva el backend de consola de Django 6.1; no envía correo real.

## Límites de seguridad

No publicar claves, `.env`, SQLite, entornos ni cachés. Usar una clave local nueva y nunca copiar la clave del código original. Se retiró la clave incrustada; no desplegar esta maqueta en producción ni introducir credenciales reales. Desactivar DEBUG y definir una clave no convierte esta base en un despliegue seguro: faltan configuración de producción y revisión de seguridad.

Referencia: [documentación oficial Django 6.1](https://docs.djangoproject.com/en/6.1/), consultada para pruebas, configuración y compatibilidad; el manifiesto no constituye evidencia de instalación.
