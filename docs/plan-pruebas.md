# Plan de pruebas y evidencia

Separar reglas puras, integración ORM/SQLite, acceso HTTP y CRUD de usuarios. Las operaciones de los demás módulos siguen pendientes. No se declara porcentaje de cobertura ni preparación para producción.

Las pruebas de Cuentas se organizan en `cuentas/tests/`, con `__init__.py` vacío y módulos `test_*.py` por comportamiento. Ejecutar `python manage.py test cuentas.tests --verbosity 1` para el paquete o `python manage.py test --verbosity 1` para la suite completa, siempre con el entorno en memoria indicado abajo. El traslado histórico es estructural: se conserva la lógica y se compara la ejecución antes y después, sin introducir un RED artificial.

Las etiquetas de módulos de Cuentas que aparecen en los registros históricos se adaptan al nuevo paquete. Los resultados, tiempos y fallos corresponden a las ejecuciones originales; esta actualización de rutas no afirma que esos comandos adaptados se hayan ejecutado nuevamente.

## Esqueleto: contrato inmediato

`EsqueletoPublicoTests` en `cuentas/tests/test_identidad.py` conserva cinco métodos públicos, actualizados intencionalmente al acceso funcional. Ahora utiliza `TestCase`: el rechazo de credenciales puede consultar identidad. El cliente Django comprueba rutas, vistas y plantillas, no un navegador ni permisos de negocio.

| Caso | Contrato del esqueleto |
|---|---|
| Reversión `cuentas:login` | `/login/` |
| Portada pública | HTTP 200, plantilla y enlace `/login/` |
| Página de login | HTTP 200, plantilla y navegación pública conectada |
| Formulario funcional | Campos habilitados y token CSRF; sin aviso de autenticación inexistente |
| Envío de credenciales ficticias | HTTP 200, errores de formulario y ausencia de sesión autenticada |

El cliente omite CSRF por defecto. Las pruebas nuevas utilizan también `Client(enforce_csrf_checks=True)`: login y salida rechazan POST sin token y aceptan el token obtenido de su formulario.

## Secuencia de evidencia

La unidad de identidad sigue RED → GREEN → revisión de refactorización, conservando el contrato público. La excepción de tamaño fue aprobada: no se comprimen ni eliminan casos para alcanzar una cifra orientativa.

1. Aislar SQLite y agregar pruebas sin implementar modelos (etapa 1).
2. Ejecutar `python manage.py test cuentas organizacion --verbosity 1` y conservar el RED real.
3. La sesión principal observa RED antes de autorizar la implementación.
4. Implementar modelos y gestor; generar migraciones iniciales nuevas con conexión en memoria para que Django pueda construir la base de pruebas del usuario personalizado.
5. Ejecutar el mismo comando dirigido y observar GREEN; revisar refactorización sin cambios cosméticos innecesarios.
6. Congelar fuentes y documentos; ejecutar las comprobaciones finales y registrar resultados, sin normalización posterior.

Un error del ejecutor no equivale a RED; si no se pueden ejecutar comandos, registrar el bloqueo. No normalizar archivos después del candidato verificado.

## Niveles de prueba y alcance

| Clase | Casos | Nivel y garantía |
|---|---|---|
| `EsqueletoPublicoTests` | 5 | Integración HTTP pública y rechazo funcional de credenciales |
| `ValidadoresIdentidadTests` | 7 | Unitarias puras con `SimpleTestCase`; sin persistencia |
| `IdentidadTests` | 39 | Metadatos, gestor y ORM/SQLite en memoria; no autorización HTTP |
| `CatalogosIdentidadTests` | 7 | Modelos y persistencia de Cargo/Delegacion; no CRUD HTTP |
| `AccesoBasicoTests` | 20 | Integración HTTP, formularios, CSRF, identidad, navegación y redirecciones |
| `RevocacionSesionTests` | 25 | ORM/transacciones y sesiones HTTP; hash, cookies, CAS y escrituras obsoletas |

Identidad T1: **58 pruebas** observadas al cerrar esa unidad; su clase pública conservaba entonces el AST de `49537a4`. T2 cambia ese contrato público intencionalmente, sin modificar el AST de las 53 pruebas de identidad respecto de `55912b6`. La selección actual `cuentas` descubre 96 métodos; la suite completa incluye además siete de organización. Los subcasos no cuentan como métodos adicionales.

Las dos clases nuevas usan `override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])` únicamente durante sus pruebas. No se cambia la configuración de producción ni las pruebas originales. Se ejecutan autenticación, sesiones y validadores reales, sin simular `authenticate`; estos casos rápidos no acreditan resistencia criptográfica del algoritmo de producción.

## Matriz de unidades

| Unidad propuesta | Pruebas unitarias de reglas previstas |
|---|---|
| Delegacion y Cargo | Implementado y probado: nombre requerido, máximo 150 y nombres repetidos permitidos |
| Usuario | Implementado y probado: rol, relaciones, normalización, contraseñas, gestor y restricciones; límites abajo |
| Item | Campos requeridos y pertenencia a cargo |
| Periodo | Orden de fechas y política de solapamiento acordada |
| Meta | Objetivo positivo, límites de peso y suma 100 solo al completar |

Las pruebas puras de validación están separadas de integración ORM/DB. Unicidad, referencias y `PROTECT` necesitan persistencia; las pruebas SQL negativas aíslan `IntegrityError` mediante `transaction.atomic`. HTTP deberá probar formularios, errores, operaciones y permisos; no se simula un CRUD para aparentar cobertura.

## Usuario: matriz estable de casos

Los estados distinguen ejecución del contrato de identidad de casos pendientes. GREEN de modelos no demuestra que exista login, revocación de sesiones ni autorización por operación.

### Validación unitaria: coherencia de las asignaciones

`cuentas.validadores` separa normalización, roles, cardinalidad y booleanos sin consultas. Las pruebas puras no demuestran restricciones de persistencia ni autorización HTTP.

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-U01 | Uno de los cuatro roles fijos | Aceptar un único rol válido | Ejecutado: validadores y metadatos |
| USR-U02 | Rol vacío, desconocido o intento de asignar varios | Rechazar; no sustituir por un rol privilegiado | Ejecutado: validadores |
| USR-U03 | Delegado sin delegación / con una delegación | Rechazar / aceptar la asignación | Ejecutado: validadores |
| USR-U04 | Funcionario sin delegación / con una delegación | Rechazar / aceptar si tiene cargo | Ejecutado: validadores |
| USR-U05 | Funcionario sin cargo / con un cargo | Rechazar / aceptar si tiene delegación | Ejecutado: validadores |
| USR-U06 | Administrador, Coordinador o Delegado sin cargo | Aceptar; el cargo es opcional | Ejecutado: validadores |
| USR-U07 | Administrador o Coordinador con o sin delegación | Aceptar; no deducir permisos de ese valor | Ejecutado: validadores, sin prueba de permisos |
| USR-U08 | Intento de asignar varias delegaciones o cargos a un usuario | Rechazar colecciones; cardinalidad máxima 1 | Ejecutado: validadores, no formularios |

### Integración ORM y base de datos

Estos casos utilizan el usuario personalizado y persistencia efímera real. Se prueban `clean`, `save`, el gestor y las restricciones SQL. Las escrituras masivas no ejecutan los validadores Python: formato de correo, recorte y reglas de contraseña no se garantizan por SQL.

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-D01 | Guardar correo ausente o duplicado exacto | Rechazar por validación; duplicado también por SQL | Ejecutado |
| USR-D02 | Correos que solo difieren en mayúsculas/minúsculas | Canonicalizar en Python; rechazar duplicados ASCII aun omitiendo `save` | Ejecutado; sin garantía Unicode completa para SQL directo |
| USR-D03 | Rol ausente o incoherencia de delegación/cargo | Rechazar en validación y SQL; validar estado efectivo con `update_fields` | Ejecutado |
| USR-D04 | Referencias válidas e inexistentes a Cargo/Delegacion | Conservar válidas; rechazar inexistentes | Ejecutado por validación ORM; caso SQL negativo de FK pendiente |
| USR-D05 | Varios usuarios comparten Cargo/Delegacion | Permitir múltiples usuarios por referencia | Ejecutado |
| USR-D06 | Contraseña y recuperación de identidad | Hash verificable; gestores rechazan contraseñas débiles o ausentes | Ejecutado; asignación directa del campo fuera del contrato seguro |
| USR-D07 | Nombres y apellidos vacíos o excesivos | Rechazar vacíos y más de 150; normalizar espacios | Ejecutado: exceso y vacíos en ORM; límite 150 en regla pura/metadatos |
| USR-D08 | Borrar catálogos referenciados, borrar usuario sin referencias o desactivarlo | `PROTECT` para catálogos; borrado de usuario sin referencias; persistir inactividad | Ejecutado; sin historial ni efectos HTTP probados |

### Integración de autenticación y HTTP

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-A01 | Correo y contraseña válidos de un usuario activo | Autenticar con correo normalizado y contraseña exacta | Ejecutado: acceso básico |
| USR-A02 | Credenciales válidas de un usuario inactivo | Denegar sin crear sesión autenticada | Ejecutado: error genérico |
| USR-A03 | Contraseña incorrecta o correo desconocido | Denegar con el mismo error, sin enumerar cuentas | Ejecutado |
| USR-A04 | Desactivar y reactivar con dos sesiones abiertas | Denegar cookies antiguas sin petición intermedia; permitir un nuevo login activo | Ejecutado: revocación por estado; cambios de asignación pendientes |

### Autorización: casos negativos y límites

La política podrá probarse con unidades puras si se separa de HTTP; el acceso efectivo a rutas u operaciones requerirá integración HTTP. Ningún caso demuestra seguridad antes de existir controles en servidor.

| ID | Caso | Resultado esperado | Nivel previsto | Estado |
|---|---|---|---|---|
| USR-P01 | Delegado/Funcionario intenta operar sobre otra delegación | Denegar, incluso con identificadores manipulados | Política unitaria e integración HTTP | Planificado |
| USR-P02 | Usuario anónimo intenta una operación protegida | Redirigir al acceso antes de buscar el objetivo | Integración HTTP | Ejecutado para usuarios |
| USR-P03 | Coordinador sin delegación intenta administrar usuarios | Denegar; el alcance global no concede esta operación | Política unitaria e integración HTTP | Ejecutado para usuarios; otros recursos pendientes |
| USR-P04 | Administrador activo administra usuarios | Permitir con los guardas de disponibilidad y referencias | Política unitaria e integración HTTP | Ejecutado para usuarios |
| USR-P05 | Cambiar el rol de menú en sesión sin cambiar la identidad autorizada | No cambiar identidad ni obtener acceso al CRUD | Integración HTTP | Ejecutado para navegación y usuarios |
| USR-P06 | Identidad con `is_staff` o `is_superuser`, sin permiso de producto | Denegar administración de usuarios | Política unitaria e integración HTTP | Ejecutado para usuarios |

### Controles de transición pendientes

La base anterior queda fuera de esta unidad: no se inspecciona, migra ni reinicia. `DJANGO_DB_NAME` selecciona `db_identidad.sqlite3` por defecto y rechaza la ruta del `db.sqlite3` anterior; las pruebas y comprobaciones usan `:memory:`. El procedimiento del primer administrador está documentado pero no ejecutado; el historial nuevo al cambiar asignaciones sigue pendiente. No se reutilizan migraciones del proyecto hermano.

## Evidencia observada de identidad

Entorno observado: Python 3.12.8, Django 6.1 y SQLite en memoria, sin instalar paquetes. Cada comando sensible define `$env:DJANGO_DB_NAME=':memory:'; $env:DJANGO_DEBUG='1'`. Los siguientes resultados corresponden al 7 de octubre de 2026:

| Etapa | Comando o selección | Resultado observado |
|---|---|---|
| RED inicial | `python manage.py test cuentas organizacion --verbosity 1` | 43 pruebas; 38 fallos esperados por modelos ausentes; 5 públicas pasan; salida 1 |
| RED adicional | Selección explícita de los 8 nuevos métodos de `IdentidadTests`, con `--verbosity 1` | 8 pruebas; 8 fallos por Usuario ausente; salida 1 |
| Generación | `python manage.py makemigrations organizacion cuentas` | Dos `0001_initial.py` nuevas; salida 0; sin aplicación local |
| Primer intento GREEN | `python manage.py test cuentas organizacion --verbosity 1` | 58 pruebas; 4 errores por fixture de correo con parte local Unicode; salida 1 |
| Corrección acotada | Comprobación de `EmailValidator` instalado y documentación oficial | `ána@example.com` rechazado; `ana@éxample.com` aceptado; se conserva prueba de normalización Unicode con dominio válido y se añade rechazo de la parte local no admitida |
| GREEN dirigido | `python manage.py test cuentas organizacion --verbosity 1` | 58 pruebas en 20.837 s; OK, sin saltos; salida 0; comprobación de sistema sin incidencias |

La revisión de refactorización no requiere cambios adicionales: no se reescribe código solo para reducir tamaño. La corrección del fixture no desactiva validadores ni retira cobertura. La API de restricciones `Q`/`Lower`, `full_clean`, gestor e identidad personalizada se contrastó con documentación oficial obtenida mediante Context7 y con el ejecutor instalado.

## Comprobaciones finales tras congelar fuentes

Ejecutar una vez cada comando aplicable, con el entorno en memoria indicado arriba:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 1
```

Comprobar también `git -c core.whitespace=cr-at-eol diff --check` exclusivamente sobre los archivos modificados de la unidad. Registrar las salidas finales en la entrega y en el documento de tarea gestionado por la sesión principal; esta tabla no anticipa resultados que aún no se han observado al editarla. No modificar fuentes ni documentos después de esas comprobaciones.

## Evidencia dirigida del acceso básico T2

Cada comando Django define primero `$env:DJANGO_DB_NAME=':memory:'; $env:DJANGO_DEBUG='1'`; no se usa `--keepdb`, servidor ni migración sobre bases locales.

| Etapa | Comando o selección | Resultado observado |
|---|---|---|
| RED inicial completo | `python manage.py test cuentas --verbosity 1` | 92 métodos; 57 entradas de fallo en 43 métodos; 49 aprobados, 0 errores; 120.851 s; salida 1 |
| RED adicional | Tres métodos de estado obsoleto, CAS sin coincidencia y rollback posterior | 3 pruebas, 3 fallos informativos; salida 1 |
| Generación | `python manage.py makemigrations cuentas --name usuario_version_sesion` | Solo `cuentas.0002_usuario_version_sesion`; salida 0; conexión en memoria |
| Primer intento GREEN | `python manage.py test cuentas --verbosity 1` | 95 métodos; 1 fallo y 54 errores de integración por falta del argumento `fetch_mode` de Django 6.1; salida 1 |
| Segundo intento GREEN | Mismo comando dirigido | 95 métodos; 1 fallo, 0 errores: sesión inactiva denegada pero con claves residuales; salida 1 |
| Corrección HTTP | `python manage.py test cuentas.tests.test_acceso cuentas.tests.test_revocacion --verbosity 1` | Primer intento bloqueado por importación de `wraps` posterior a su uso; corregido. Ejecución posterior: 44 pruebas, OK, 0.575 s |
| GREEN dirigido | `python manage.py test cuentas --verbosity 1` | 96 métodos, OK, 90.057 s; sin saltos; salida 0; comprobación de sistema sin incidencias |

El primer comando RED superó inicialmente 120 segundos sin resumen; ese intento no se contabiliza como evidencia completa. Los errores de diagnóstico de pruebas se corrigieron antes del RED final sin implementar autenticación.

La prueba adicional de una instancia nueva con PK existente confirma que la validación impide reemplazar identidad y reiniciar la versión; no se presenta como un RED adicional. La revisión de refactorización tras GREEN no exige cambios cosméticos.

### Garantías y límites de T2

- Sesión anónima y reingreso del mismo usuario rotan; salida GET no cierra y POST vacía la sesión. CSRF real se verifica en ambos formularios.
- Los cuatro roles muestran su plantilla y menú persistidos, con aviso de datos y acciones no implementados. Ni una sesión falsificada ni banderas técnicas sustituyen el rol.
- `next` admite una ruta local y rechaza origen externo, URL relativa a protocolo de otro origen, esquemas inseguros y descenso HTTPS a HTTP; se usan las reglas incorporadas de Django.
- La versión y el hash de contraseña invalidan cookies antiguas; las claves de respaldo siguen esas mismas reglas. La desactivación se resuelve como anónima y el inicio protegido vacía los residuos de autenticación.
- Se prueban transiciones y guardados obsoletos, versión manipulada, guardados parciales efectivos, rechazo de `update`/`bulk_update` protegidos y continuidad de actualizaciones ordinarias. Un CAS real con versión no coincidente devuelve cero filas; otro caso verifica el rechazo de ese resultado en `save`.
- Rollback externo, validación fallida y fallo de escritura posterior a CAS no dejan estado ni versión persistidos parcialmente. No se demuestra concurrencia multiproceso ni cancelación de solicitudes en curso.
- Expiración, límites de intentos y recordar sesión no están adoptados. No se prueban los antiguos límites de 30 minutos/8 horas/5 por cuenta/50 por IP en 15 minutos. CRUD, ámbitos, permisos operativos e historial siguen pendientes; la revisión nativa no está aprobada.

## Registro de cada ejecución

Anotar comando, entorno, fecha, salida resumida exacta, código de salida y casos pendientes. “Planificado”, “bloqueado” y “ejecutado” no son intercambiables. No se ejecutó servidor ni prueba de navegador; el acceso no se declara listo para producción.

## CRUD de usuarios T3

| Clase nueva | Métodos | Alcance |
|---|---:|---|
| `PruebasPermisos` | 6 | Política pura, anónimo, vigencia, rol y ausencia de autoridad técnica |
| `PruebasFormulariosUsuario` | 18 | Campos explícitos, normalización, contraseñas, roles, referencias y errores de campos excluidos |
| `PruebasCrudUsuarios` | 42 | HTTP/CSRF, persistencia, búsqueda, guardas, sesiones, referencias históricas y servicios |
| `PruebasConcurrenciaAdministrativa` | 1 | Dos subcasos de reducciones opuestas con conexiones reales SQLite compartiendo memoria |

La selección añade 67 métodos a los 103 anteriores. El AST anterior se conserva; la suite completa debe ejecutarse para probar regresión. MD5 se limita a las clases nuevas que necesitan contraseñas; no cambia los hashers de la aplicación ni acredita resistencia criptográfica.

### Evidencia y fallos de preparación

- RED STAGE1: 50 métodos en 0,495 s, 139 entradas de fallo (109 subcasos y 30 directas), cero errores y cero métodos aprobados. Los diagnósticos indican políticas, formularios y rutas ausentes, sin caída de descubrimiento.
- Primer GREEN de esos 50 métodos: 1,031 s, sin fallos ni errores.
- Ampliación a 66 métodos: 1,187 s, sin fallos ni errores. Incluye actor persistido obsoleto o falsificado, conflicto de estado, rollback posterior al CAS, duplicado SQL e historial del objetivo.
- Se añadió un método de correo malformado y nombres vacíos antes de congelar: los validadores T1 devuelven diccionarios que deben adaptarse a listas en `clean_<campo>`. Las comprobaciones finales se registran en la entrega y en la tarea administrada por la sesión principal, sin anticipar resultados.

### Límites de la prueba

- La carrera usa `TransactionTestCase`, dos conexiones reales SQLite y barrera/uniones con tiempos acotados. Enfrenta desactivaciones y cambios de rol opuestos; admite rechazo de ambas solicitudes ante bloqueo, sin prometer progreso ni reintento. Debe conservar al menos un administrador activo y no aceptar ambas reducciones.
- No simula bloqueos de fila ni demuestra ejecución multiproceso, otros motores, producción o todas las intercalaciones posibles. La actualización neutra previa a las lecturas es una escritura SQLite real.
- El duplicado de guardado inyecta una segunda inserción real que causa `IntegrityError`, después de una primera inserción dentro del servicio. Verifica rollback y respuesta segura; no se presenta como una carrera de unicidad real entre procesos.
- El conflicto HTTP cambia el estado después de validar y antes del servicio. Otro caso inyecta un bloqueo después del CAS para comprobar rollback. Estos casos de fallos controlados no sustituyen la carrera real de disponibilidad.
- Los registros `LogEntry` de autor y objetivo se crean realmente en la base efímera. `ProtectedError` se inyecta para probar traducción futura, sin inventar relaciones históricas inexistentes. El CRUD no crea auditoría nueva.
- La captura de estado cubre conflictos entre lectura del POST y escritura; no introduce control de versiones entre GET y POST. Las operaciones fuera de los servicios y SQL directo no están cubiertos por esta frontera.
- GET no muta; POST y CSRF real son obligatorios. La contraseña propia mantiene el cliente actual y revoca cookies capturadas y otras sesiones. Se verifica autorización antes de buscar objetos y revalidación del actor en las tres mutaciones.
- Expiración, límites de intentos, CRUD de los demás módulos y revisión nativa siguen pendientes.

## Renombre de Administrador R1

El valor vigente es `Administrador`; el valor heredado `Superadmin` solo corresponde a la migración y a pruebas negativas. Se conservan los 170 métodos históricos con cambios de nombre, sin atribuirles nuevos resultados hasta ejecutar la regresión completa.

| Prueba nueva | Métodos | Garantía acotada |
|---|---:|---|
| `ContratoNombreAdministrador` | 5 | Enum de cuatro roles, campo de 13 caracteres y check, opciones de creación/edición, rechazo del valor heredado y política vigente |
| `MigracionRolTests` | 1 | Ida y vuelta de 0002 a 0003 con modelos históricos y restauración de las hojas actuales incluso ante un fallo |

La migración compara todos los campos de seis cuentas de roles y estados mixtos, incluidos hash de contraseña, fechas, banderas técnicas y versiones de sesión. Compara también FK, membresías M2M, catálogos, grupos, permisos y registros `LogEntry` cuyo autor es cada cuenta. Solo `rol` cambia en la ida; la vuelta restaura la instantánea completa. Comprueba longitud, opciones, check SQL de ambos esquemas y conservación de las demás restricciones.

- RED observado: `python manage.py test cuentas.tests.test_permisos --verbosity 1`, con entorno en memoria; 10 métodos en 0,611 s, cinco fallos de aserción y cero errores. Dos fallos son subcasos de formularios. No se usa una importación fallida como evidencia.
- GREEN inicial: `python manage.py test cuentas.tests.test_migracion_rol cuentas.tests.test_permisos --verbosity 1`; 12 métodos en 1,556 s, OK. Se añadió un caso negativo de modelo después del RED.
- Las comprobaciones finales se registran en la entrega y en la tarea de la sesión principal. No se modifican documentos después de verificarlas.
- Ninguna base local fue inspeccionada o migrada; la prueba se limita a SQLite en memoria. MySQL y despliegue no están verificados. Un despliegue posterior requiere detener procesos y escrituras, pues no existe compatibilidad simultánea con ambos valores.
- No se amplían permisos ni se implementan operaciones de Coordinador, Delegado o Funcionario. Las pruebas funcionales no constituyen aprobación de revisión nativa.

## Entrega de Cuentas al equipo: E1 y E2

`cuentas.tests.test_contratos` conserva ocho pruebas sin base de datos para el contrato compartido: campos, orden, instantánea completa, mutaciones, clave de identidad excluida, objetos compartidos, lista de campos privados y dependencia servicios-formularios. E2 no modifica esas pruebas ni las 176 anteriores.

| Selección nueva | Alcance |
|---|---|
| `cuentas.tests.test_preparacion_equipo` | Catálogos vacíos, parciales y disponibles; avisos basados en querysets actuales; acceso sin consultas adicionales; alta HTTP de roles globales sin catálogos; rechazo de asignaciones obligatorias ausentes; edición sin relajar reglas; rechazo de avisos enviados como POST |
| `organizacion.test_catalogos_demo` | Confirmación y DEBUG antes de consultar; creación/reutilización secuencial; catálogos ajenos y cuentas intactos; rechazo de duplicados antes de escribir; rollback ante fallo de segunda creación; ayuda segura ante esquema no disponible; errores de programación no ocultados |

La integración prepara las muestras únicamente mediante `call_command` en la base efímera, ingresa realmente como Administrador y crea Delegado y Funcionario por el CRUD existente con FK válidas y hash verificable. Repetir la preparación conserva los registros de cuentas. MD5 se limita a las nuevas clases de prueba mediante `override_settings`; la configuración de la aplicación no cambia. Las pruebas históricas de CSRF permanecen sin modificaciones.

RED observado antes del cambio funcional: 18 métodos en 0,208 s, 20 entradas de fallo de aserción en 16 métodos y dos métodos aprobados, sin errores de descubrimiento ni saltos. Faltaban el comando y los avisos. Primer GREEN dirigido: 18 métodos en 0,353 s, todos aprobados. Las comprobaciones finales y cualquier caso añadido se registran después de ejecutarse en la entrega y la tarea gestionada por la sesión principal, no se anticipan resultados.

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
python manage.py test cuentas.tests.test_preparacion_equipo organizacion.test_catalogos_demo --verbosity 1
python manage.py test cuentas organizacion --verbosity 1
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 1
```

No ejecutar el comando de demostración directamente sobre bases locales para verificar esta entrega, ni usar `--keepdb`. Los fallos inyectados verifican traducción y rollback con una primera inserción real en memoria; no acreditan concurrencia multiproceso. La repetición concurrente no se promete porque los nombres de catálogo no son únicos. MySQL, navegador, servidor y despliegue no están verificados; la revisión nativa permanece pendiente.

## Mi cuenta MC1

`cuentas.tests.test_mi_cuenta` verifica el perfil propio y el cambio de contraseña para los cuatro valores reales de `Rol`, sin modificar las pruebas anteriores.

| Frontera | Casos comprobados |
|---|---|
| Perfil y navegación | Nombre, correo, rol y asignaciones propios; consulta sin escrituras; enlace compartido; identificadores de consulta ignorados |
| Autorización HTTP | Anónimo, inactivo y sesión revocada tras reactivación; métodos restringidos; CSRF real con rechazo sin token y aceptación con token |
| Contraseña | Actual incorrecta o recortada, campos vacíos, confirmación distinta y contraseña débil; errores sin cambiar cuenta ni clave de sesión; espacios exactos en la nueva |
| Protección de campos | Campos forjados rechazados; identidad, asignaciones, banderas técnicas, versión y datos adicionales de sesión intactos |
| Sesiones | Rotación y continuidad del cliente actual; cookie anterior y otro cliente rechazados en la próxima petición |
| Servicio | Relectura persistida frente a atributos falsificados; actor anónimo, inexistente o inactivo; hash obsoleto por contraseña o reactivación; revalidación de contraseña y rollback posterior a escritura |

RED observado con el ejecutor dirigido: 16 métodos, 55 fallos de aserción, cero errores y salida 1; faltaban rutas y servicio. Primer GREEN del mismo comando: 16 métodos aprobados en 0,804 s. Se añadió después un caso de conservación de banderas técnicas y datos de sesión. La revisión de refactorización conserva el servicio independiente de formularios, sin nuevas capas ni cambios cosméticos.

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
.\venv\Scripts\python.exe manage.py test cuentas.tests.test_mi_cuenta --verbosity 1
.\venv\Scripts\python.exe manage.py test cuentas.tests.test_acceso cuentas.tests.test_revocacion cuentas.tests.test_crud_usuarios --verbosity 1
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test --verbosity 1
git -c core.whitespace=cr-at-eol diff --check
```

Congelar fuentes y documentos antes de las comprobaciones finales; registrar sus resultados en la entrega y en la tarea gestionada por la sesión principal, sin anticiparlos aquí. MD5 solo se usa en la clase nueva bajo `override_settings`. Los conflictos y fallos de escritura inyectados no demuestran concurrencia multiproceso; la cobertura se limita a SQLite en memoria y al cliente HTTP de Django. No se inspeccionan bases locales ni se acredita navegador, MySQL, producción o aprobación de revisión nativa.

## Mi cuenta MC2: errores y ayudas en español

Las dos vistas propias crean un contexto `with translation.override("es")` nuevo dentro de cada invocación, durante la construcción, validación, servicio y renderizado inmediato. Se utiliza el catálogo instalado de Django 6.1.2, sin copiar traducciones a producción ni modificar `LANGUAGE_CODE`, los validadores o los formularios administrativos. Al salir de la vista se restaura el idioma anterior, también ante excepciones y solicitudes solapadas.

Tres métodos nuevos comprueban, con idioma activo `en` y configuración global `en-us`:
- Campos obligatorios, contraseña actual incorrecta y confirmación diferente.
- Contraseñas cortas, comunes, numéricas y similares al correo; códigos de validación originales, cuenta y sesión intactas.
- Todas las ayudas de los validadores en GET y POST inválido; errores del servicio en español y ayuda administrativa todavía en inglés.

RED observado con `venv/Scripts/python.exe manage.py test cuentas.tests.test_mi_cuenta --verbosity 1`: 20 métodos, 10 fallos de aserción, cero errores, salida 1. Se corrigió la expectativa del nombre del campo similar a `correo`, que es el nombre real del modelo, antes de GREEN. Primer GREEN del mismo comando: 20 métodos aprobados en 0,656 s, salida 0. Ese primer candidato usaba decoradores locales, corregidos después por el caso de solapamiento indicado abajo.

Corrección acotada: el decorador instalado conserva `old_language` en una instancia compartida. Una prueba nueva `SimpleTestCase` coordina dos hilos mediante eventos, sin ORM, usuarios persistidos ni conexiones de base de datos. Hace entrar un solicitante `en`, luego otro `fr`, y salir al primero antes del segundo; comprueba idioma español dentro y restauración individual fuera para GET y POST, con renderizado normal y con excepción propagada. RED: 21 métodos, cuatro fallos de aserción (el primero restauraba `fr`), cero errores, salida 1. GREEN inicial tras crear contextos por invocación: 21 métodos aprobados en 0,482 s, salida 0. La revisión de refactorización no introduce capas ni cambia las reglas de contraseña o sesión.

Normalizar y congelar estos archivos antes de repetir el comando dirigido y las comprobaciones finales indicadas arriba. Sus resultados se registran en la entrega y en la tarea administrada por la sesión principal. MC2 no acredita pruebas en navegador ni aprobación nativa; MC3 se verifica por separado.

## Mensajes de login LF1

El acceso valida el formato del correo en servidor con `EmailField`, conserva el límite de 254 caracteres y declara mensajes propios en español para obligatoriedad, formato, longitud y caracteres nulos. No se cambia el idioma global ni la vista de autenticación. El correo sigue recortándose y convirtiéndose a minúsculas; la contraseña conserva sus espacios exactos.

`cuentas.tests.test_mensajes_login` añade ocho métodos HTTP/ORM, con idioma activo `en` y configuración `en-us`:

| Frontera | Garantía comprobada |
|---|---|
| Validación | Campos vacíos, correos malformados, límite de 254 frente a 255 caracteres y carácter nulo en contraseña; mensajes en español |
| Presentación | Etiquetas asociadas al campo, `aria-invalid`, `aria-describedby` y lista de errores identificada; estilo `emsg` y alertas |
| Credenciales | Contraseña incorrecta, cuenta inactiva y correo desconocido reciben el mismo mensaje genérico en `banner bad`, sin sesión autenticada ni contraseña renderizada |
| Continuidad | Correo y `next` conservados al fallar; ingreso real de los cuatro roles, correo normalizado y espacios exactos de contraseña |

El formulario usa `novalidate` para que los mensajes nativos del navegador no sustituyan la validación española del servidor. Django sigue generando los atributos y las listas que asocian cada error a su campo; no se duplican identificadores manualmente. El cliente HTTP no demuestra el anuncio efectivo por un lector de pantalla.

Preparación: la primera ejecución tuvo ocho fallos de aserción y cuatro errores por consultar un campo ausente; se corrigió la aserción sin cambiar producción. RED significativo posterior: ocho métodos en 0,106 s, doce fallos de aserción, cero errores, salida 1. Primer candidato funcional: un fallo por usar un código de validador incorrecto. Tras verificar `null_characters_not_allowed` en Django instalado, GREEN: ocho métodos en 0,105 s, salida 0. La revisión de refactorización conserva los mecanismos de Django sin añadir capas ni cambios cosméticos.

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
.\venv\Scripts\python.exe manage.py test cuentas.tests.test_mensajes_login --verbosity 1
.\venv\Scripts\python.exe manage.py test cuentas.tests.test_acceso cuentas.tests.test_mi_cuenta --verbosity 1
.\venv\Scripts\python.exe manage.py test --verbosity 1
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
git -c core.whitespace=cr-at-eol diff --check
```

La regresión de acceso existente comprueba CSRF real, rotación de sesión y seguridad de `next`; no se reemplazan esos casos. Normalizar y congelar antes de la verificación final, cuyos resultados se registran en la entrega y en la tarea administrada por la sesión principal. SQLite en memoria y el cliente Django no acreditan navegador, MySQL, producción ni revisión nativa. No se modifica una base local, no se promete igualdad temporal del rechazo y no se añaden límites de intentos.
