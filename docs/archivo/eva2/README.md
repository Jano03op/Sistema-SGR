# Sistema de Gestión de Resultados — base EVA 2

Base de estructura preparada por Joaquín para el trabajo del equipo, lista para continuar la integración local con Cuentas. La identidad y sus catálogos mínimos tienen modelos y validación. Existe acceso básico por correo y CRUD de usuarios exclusivo de Administrador activo. Los demás tableros y operaciones siguen pendientes. **No está preparada para producción ni cuenta con aprobación de revisión nativa.** El alcance EVA 2 es una propuesta pendiente de validación del profesor.

## Lectura inicial

1. Revisar [alcance EVA 2](docs/alcance-eva2.md) y [diccionario de datos](docs/diccionario-datos.md).
2. Revisar el contrato de identidad implementado y acordar [roles y permisos](docs/roles-permisos.md) por operación.
3. Asignar responsables en [trabajo del equipo](docs/trabajo-equipo.md).
4. Registrar evidencia con el [plan de pruebas](../../plan-pruebas.md).

Estos Markdown son la fuente versionable. Los dos DOCX originales no son necesarios dentro del repositorio ni deben copiarse para completar esta base.

### Dónde continuar el trabajo

```text
cuentas/             Identidad, acceso y administración de usuarios
  contratos.py       Campos compartidos e instantánea de edición
  servicios.py       Escrituras autorizadas de usuarios
  migrations/        Migraciones propias de Cuentas
  tests/             Pruebas por comportamiento; __init__.py vacío
organizacion/        Catálogos de delegaciones y cargos
docs/                Guías y acuerdos del equipo
manage.py            Entrada de los comandos de Django
```

Para conectar otra aplicación, comenzar por [integración con Cuentas](docs/integracion-cuentas.md); no copiar tablas ni asumir permisos de negocio por el rol.

## Verificar el entorno: Windows PowerShell

Ejecutar desde la raíz del proyecto. Esta verificación no prepara datos locales; la demostración persistente se describe más abajo.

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

### Base local del equipo

La base predeterminada es `db_equipo_demo.sqlite3` en la raíz del proyecto, seleccionada para conservar los datos locales del equipo. `DJANGO_DB_NAME` en el entorno del proceso Django siempre prevalece, incluido `:memory:`; las rutas relativas se resuelven desde esa raíz. La configuración rechaza valores vacíos y la ruta de `db.sqlite3` anterior: no inspeccionarla ni ejecutar migraciones sobre ella.

Cambiar el valor predeterminado no cambia una variable que ya esté definida en la terminal. Para usar la base del equipo, detener Django y ejecutar en PowerShell `$env:DJANGO_DB_NAME = 'db_equipo_demo.sqlite3'` o quitar la selección anterior con `Remove-Item Env:DJANGO_DB_NAME` si existe; después reiniciar Django. No usar la preparación de base nueva sobre el archivo del equipo existente.

Las pruebas usan SQLite en memoria mediante `DATABASES['default']['TEST']['NAME']`. Para aislar también la conexión de desarrollo durante cualquier comando de verificación, definir explícitamente el entorno en cada ejecución:

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
python manage.py test cuentas.tests organizacion --verbosity 1
```

Durante la verificación, no usar `--keepdb` ni ejecutar `migrate` sobre datos locales. El ejecutor de pruebas aplica las migraciones únicamente a su base efímera. La preparación manual de una base nueva requiere el procedimiento separado de demostración.

El renombre de Superadmin a Administrador está implementado en código y en la migración reversible `cuentas.0003_renombrar_superadmin_administrador`. Las verificaciones del renombre se realizaron en memoria, sin aplicar migraciones sobre bases locales. El código vigente solo acepta `Administrador`; el valor anterior se transforma exclusivamente mediante esa migración. En un despliegue posterior autorizado se deben detener todos los procesos y escrituras durante la transición: los procesos antiguos no son compatibles con el nuevo valor. La reversión requiere igualmente detener escrituras y desplegar código compatible con el esquema restaurado. La prueba de ida y vuelta se limita a SQLite en memoria; no acredita MySQL.

### Identidad implementada y límites

- `AUTH_USER_MODEL = 'cuentas.Usuario'`: `AbstractUser` sin `username`, con correo obligatorio y único como `USERNAME_FIELD`; nombres y apellidos obligatorios de hasta 150 caracteres.
- Correo: `strip().lower()` sobre la dirección completa antes de validarla, hasta 254 caracteres. Se usa la sintaxis aceptada por `EmailValidator` de Django; no se incorpora soporte SMTPUTF8 para partes locales como `ána`.
- Rol explícito y único: Administrador, Coordinador, Delegado o Funcionario. Delegado requiere delegación; Funcionario requiere delegación y cargo. Cargo y delegación son catálogos compartidos con nombre obligatorio, sin unicidad de nombre presumida.
- `create_user` rechaza banderas privilegiadas y booleanos ambiguos. `create_superuser` exige banderas técnicas verdaderas y un rol válido explícito: no lo convierte automáticamente en Administrador. Ambos validan la contraseña con Django antes de almacenar su hash.
- `REQUIRED_FIELDS` solicita nombres, apellidos y rol para la integración técnica. Las FK siguen siendo condicionales: un alta técnica de Delegado o Funcionario también debe proporcionarlas; el asistente estándar no las solicita automáticamente.
- `save` y `full_clean` comparten las reglas; los guardados parciales validan el estado que realmente se persistiría. `bulk_create`, `QuerySet.update` y SQL directo no ejecutan estos métodos.
- La base comprueba el rol permitido y la presencia de las FK condicionadas; también protege correo exacto y `Lower(email)` en el SQLite probado. SQLite `lower` no reproduce todo el comportamiento Unicode de Python: no se promete canonicalización ni unicidad Unicode completa para escrituras que omiten la validación.
- Las FK de Usuario a catálogos usan `PROTECT`. Un usuario sin referencias protegidas puede eliminarse; no existen tablas nuevas de historial ni garantía universal de protección de futuras referencias.

Las banderas `is_staff` y `is_superuser` son mecanismos técnicos de Django, no pruebas de autorización de negocio. Solo el CRUD de usuarios aplica permisos por operación; no existe auditoría nueva del producto.

### Acceso básico y revocación

- `/login/` (`cuentas:login`) utiliza `LoginView` y `FormularioDeAcceso`, basado en `AuthenticationForm`. Normaliza el correo completo; no recorta la contraseña. Credenciales incorrectas, cuentas desconocidas e inactivas reciben el mismo error genérico.
- `/cuentas/inicio/` (`cuentas:inicio`) exige autenticación. Selecciona una de cuatro plantillas por `request.user.rol`; la navegación y el nombre provienen de esa identidad, no de valores arbitrarios en la sesión. Administrador tiene acceso a usuarios; agenda, indicadores y demás operaciones no están implementados.
- `/cuentas/salir/` (`cuentas:salir`) solo cierra mediante POST con CSRF y vacía la sesión. El login también exige CSRF, rota la sesión incluso al reingresar con la misma cuenta y utiliza las reglas de redirección segura de Django para `next`.
- El hash de sesión incorpora el hash de contraseña y `version_sesion`, también para `SECRET_KEY_FALLBACKS`. Cada cambio persistido de `is_active` incrementa la versión: reactivar no revive cookies anteriores. La revocación actúa en la siguiente resolución de identidad; no cancela solicitudes en curso.
- `save` conserva la versión autoritativa y rechaza sobrescribir implícitamente un estado activo cambiado desde la lectura. Una escritura condicional CAS comprueba versión y estado dentro de una transacción; no se atribuyen bloqueos de fila a SQLite. `update` y `bulk_update` públicos rechazan `is_active` y `version_sesion`. SQL directo y accesos internos no constituyen una frontera de permisos.

Solo se adoptó acceso básico. Quedan pendientes políticas de expiración, límites de intentos y recordar sesión; no se adoptaron 30 minutos de inactividad, 8 horas absolutas ni límites de 5 intentos por cuenta/50 por IP en 15 minutos. Django no incorpora por ello un limitador de intentos. La revisión nativa permanece pendiente.

### Mi cuenta

Los cuatro roles activos pueden abrir **Mi cuenta** desde la navegación compartida:

- `GET /cuentas/mi-cuenta/` (`cuentas:mi_cuenta`) muestra nombre, correo, rol, delegación y cargo propios, solo para consulta. La identidad procede exclusivamente de la sesión; la ruta no recibe un identificador de usuario.
- `POST /cuentas/mi-cuenta/contrasena/` (`cuentas:cambiar_contrasena`) exige CSRF, contraseña actual, nueva contraseña y confirmación. Utiliza `PasswordChangeForm` y los validadores de Django, sin recortar espacios.
- Solo cambia el hash de contraseña. No permite editar identidad, asignaciones, estado, privilegios ni versión de sesión; rechaza campos adicionales enviados en el formulario.
- El servicio vuelve a comprobar la cuenta persistida activa, el hash de la sesión y la contraseña actual bajo protección de escritura. Conflictos y bloqueos se rechazan sin reintento ni cambios parciales.
- `update_session_auth_hash` conserva y rota la sesión actual. La cookie anterior y las demás sesiones se rechazan en su próxima solicitud; no se cancelan solicitudes en curso.

Para corregir datos del perfil, contactar a un Administrador. Esta pantalla no concede acceso al CRUD administrativo. La recuperación sin sesión se ofrece por separado desde el acceso; véase [recuperación de contraseña y SMTP](../../recuperacion-contrasena.md).

### Administración de usuarios

- Listado `/cuentas/usuarios/`: búsqueda por correo, nombres y apellidos, consulta truncada a 100 caracteres, orden por correo e identificador, 20 usuarios por página.
- Alta `/cuentas/usuarios/nuevo/`, edición `/cuentas/usuarios/<pk>/editar/` y eliminación `/cuentas/usuarios/<pk>/eliminar/`. GET solo consulta; las escrituras requieren POST y CSRF.
- Todas las vistas autorizan antes de buscar el objetivo. Los anónimos y las sesiones revocadas van al acceso; los demás roles reciben 403 incluso ante un identificador inexistente. Coordinador no administra usuarios.
- El servicio vuelve a leer el actor persistido. Los formularios y servicios rechazan campos ajenos al contrato, incluidos hash, privilegios técnicos y versión de sesión. La edición conserva las banderas técnicas existentes.
- Alta exige contraseña y confirmación; edición permite dejar ambas vacías para conservar el hash. Se conservan espacios, se valida contra la identidad normalizada y se almacena mediante los mecanismos de Django.
- No se puede desactivar ni eliminar la propia cuenta administrativa. Tampoco reducir el último Administrador activo. Cambiar el rol propio requiere otro Administrador activo y redirige al inicio del nuevo rol.
- Cambiar la contraseña propia rota la cookie y conserva únicamente la sesión actual legítima; invalida cookies capturadas y otras sesiones. La desactivación/reactivación reutiliza la revocación T2.
- El borrado físico bloquea referencias protegidas y registros administrativos de Django tanto del autor como del objetivo. Las FK salientes a catálogos no impiden borrar usuarios; las membresías técnicas no son historial de negocio. Este CRUD no genera auditoría nueva.
- En SQLite, una escritura neutra adquiere el bloqueo de escritor antes de leer los guardas y mutar, en una misma transacción. Bloqueos y estados cambiados se rechazan con HTTP 409 y rollback, sin reintento ni detalles SQL. La carrera probada usa dos conexiones compartiendo memoria, no procesos independientes ni una base de producción.

### Demostración del equipo: base nueva y preparación explícita

Para un integrante que acaba de clonar, el siguiente procedimiento es **manual**: crea su propia base y cuenta Administrador; no reproduce automáticamente las cuentas de otra persona. SQLite está ignorado por Git: **clonar no trae la base ni los accesos de demostración**. Utilizar datos ficticios y una ruta nueva alternativa, nunca `db_equipo_demo.sqlite3` (puede existir ya), `db.sqlite3`, `db_demo_sgr.sqlite3` ni una base compartida. Detener la aplicación antes de preparar la base y aplicar migraciones. Con el entorno virtual activo, ejecutar desde la raíz en una misma sesión de PowerShell:

```powershell
$env:DJANGO_DB_NAME = Join-Path (Get-Location).Path 'db_practica_nueva.sqlite3'
if (Test-Path -LiteralPath $env:DJANGO_DB_NAME) { throw 'Seleccione otra ruta nueva; no reutilice una base existente.' }
$env:DJANGO_SECRET_KEY = (python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DJANGO_DEBUG = '1'
$env:DJANGO_ALLOWED_HOSTS = 'localhost,127.0.0.1'
python manage.py migrate
python manage.py preparar_catalogos_demo --confirmar-demo
python manage.py createsuperuser --email administrador@example.com --first_name "Nombre" --last_name "Apellido" --rol Administrador
python manage.py runserver 127.0.0.1:8000
```

Si la ruta alternativa ya existe, detenerse y elegir otro nombre nuevo antes de ejecutar migraciones; no borrar ni sobrescribir el archivo. Mantener esa selección explícita también en futuras sesiones para usar la base propia, no la predeterminada del equipo. Detenerse si cualquier comando falla. El asistente solicita la contraseña sin incorporarla al comando; no aceptar una contraseña débil. No publicar la clave ni la base; conservar la misma clave de forma privada si se reinicia la sesión de desarrollo. `.env` no se carga automáticamente. `:memory:` solo sirve para verificación, no para esta demostración persistente.

Abrir `http://127.0.0.1:8000/login/`, ingresar con la cuenta Administrador y acceder a **Usuarios → Crear usuario** para crear cuentas de prueba propias. Administrador y Coordinador no necesitan catálogos. Para Delegado seleccionar una delegación; para Funcionario seleccionar delegación y cargo. Informar contraseñas propias y su confirmación en cada alta, sin publicarlas. Los inicios de esos roles existen, pero sus operaciones de negocio siguen pendientes; Coordinador todavía no dispone de CRUD de Organización.

`preparar_catalogos_demo` es optativo: solo agrega o reutiliza **Delegación de demostración** y **Cargo de demostración**, sin crear usuarios ni modificar cuentas. Requiere `--confirmar-demo` y DEBUG activo. En ejecuciones secuenciales reutiliza una única coincidencia exacta sin sobrescribirla; ante nombres de muestra duplicados aborta sin seleccionar una fila arbitraria. Un fallo revierte las escrituras de esa ejecución. No ejecutarlo concurrentemente ni usarlo como semilla de producción; DEBUG no es una garantía global de seguridad.

La herramienta es temporal mientras el equipo desarrolla el CRUD de Organización, no un catálogo de negocio predeterminado ni un endpoint HTTP. Si los catálogos están vacíos, el formulario informa los requisitos faltantes sin bloquear los roles globales ni debilitar la validación. Véase [integración con Cuentas](docs/integracion-cuentas.md). Las banderas técnicas no conceden autoridad del producto y el administrador de Django no se registra como un CRUD alternativo.

### Accesos ya preparados en el equipo local del usuario

La base seleccionada `db_equipo_demo.sqlite3` ya tenía las migraciones aplicadas hasta Cuentas `0003`. Se reutilizaron **Delegación de demostración** y **Cargo de demostración**, sin modificar los tres usuarios anteriores; el total local quedó en seis. Las nuevas cuentas están activas y no tienen banderas staff/superuser:

| Correo ficticio | Rol | Asignaciones |
| --- | --- | --- |
| `funcionario@example.com` | Funcionario | Delegación y cargo de demostración |
| `delegado@example.com` | Delegado | Delegación de demostración |
| `coordinador@example.com` | Coordinador | Sin asignaciones obligatorias |

Estos accesos **solo existen en esa base local**, no en el repositorio. Sus identificadores no son valores portables para otras instalaciones. La contraseña compartida de demostración se comunica exclusivamente por un canal privado; no se documenta ni se usa en producción. No repetir el bloque de preparación de base nueva sobre ese archivo existente. Para utilizarlo localmente, usar la base predeterminada `db_equipo_demo.sqlite3` con DEBUG activo y acceder por `/login/`, sin volver a crear las cuentas ni ejecutar migraciones ya aplicadas. Si la terminal conserva otra selección de `DJANGO_DB_NAME`, cambiarla o quitarla explícitamente como se indica arriba antes de reiniciar Django.

Última comprobación observada: login y logout de las tres cuentas mediante cliente HTTP local con CSRF activo. No fue una prueba en navegador, MySQL ni producción. Esta actualización documental no vuelve a ejecutar esos comandos.

## Versiones y navegación

- Línea base observada por la sesión principal: Python 3.12.8 y Django 6.1; no se instalaron paquetes durante la preparación.
- El manifiesto conserva `Django>=6.1,<6.2`. La documentación oficial 6.1 declara Python 3.12–3.14; recomienda la última revisión de cada serie. La reproducción exacta y disponibilidad del paquete deben comprobarse en cada entorno; no se afirma compatibilidad probada con otras revisiones.
- Rutas conectadas: portada pública `/`, acceso `/login/`, inicio protegido `/cuentas/inicio/`, Mi cuenta y cambio de contraseña propios, salida POST `/cuentas/salir/` y las cuatro rutas de usuarios indicadas arriba.
- Los demás menús son marcadores pendientes; no prueban módulos operativos. El administrador de Django no sustituye un CRUD de negocio.
- SQLite se conserva exclusivamente como base local de desarrollo. No se define una base de producción. `MAILERS` usa consola por defecto; el envío SMTP es optativo mediante variables de entorno. Véase [configuración y límites de recuperación](../../recuperacion-contrasena.md).

## Límites de seguridad

No publicar claves, `.env`, SQLite, entornos ni cachés. Usar una clave local nueva y nunca copiar la clave del código original. No desplegar esta base en producción ni utilizar cuentas reales de producción para probarla. Desactivar DEBUG y definir una clave no convierte esta base en un despliegue seguro: faltan políticas de autenticación, configuración de producción y revisión de seguridad.

Las clases nuevas de pruebas de acceso, revocación, formularios y CRUD utilizan MD5 exclusivamente bajo `override_settings` para reducir tiempo de ejecución. La configuración de hash de contraseñas de la aplicación no se modifica; las pruebas originales conservan los hashers de Django. Las pruebas rápidas verifican el comportamiento, no la resistencia criptográfica del algoritmo de producción.

Referencia: [documentación oficial Django 6.1](https://docs.djangoproject.com/en/6.1/), consultada para pruebas, configuración y compatibilidad; el manifiesto no constituye evidencia de instalación.
