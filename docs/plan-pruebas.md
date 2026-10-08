# Plan de pruebas y evidencia

Separar reglas puras, integración ORM/SQLite y acceso HTTP básico de CRUD y autorización pendientes. No se declara porcentaje de cobertura ni preparación para producción.

## Esqueleto: contrato inmediato

`EsqueletoPublicoTests` en `cuentas/tests.py` conserva cinco métodos públicos, actualizados intencionalmente al acceso funcional. Ahora utiliza `TestCase`: el rechazo de credenciales puede consultar identidad. El cliente Django comprueba rutas, vistas y plantillas, no un navegador ni permisos de negocio.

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
| USR-U06 | Superadmin, Coordinador o Delegado sin cargo | Aceptar; el cargo es opcional | Ejecutado: validadores |
| USR-U07 | Superadmin o Coordinador con o sin delegación | Aceptar; no deducir permisos de ese valor | Ejecutado: validadores, sin prueba de permisos |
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
| USR-P02 | Usuario anónimo intenta una operación protegida | Impedir acceso; respuesta concreta según contrato HTTP futuro | Integración HTTP | Planificado |
| USR-P03 | Superadmin/Coordinador sin delegación intenta una operación no permitida a su rol | Denegar; el valor vacío y el alcance global no conceden la operación | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P04 | Usuario intenta una operación permitida a su rol y ámbito | Permitir solo tras confirmar el permiso concreto | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P05 | Cambiar el rol de menú en sesión sin cambiar la identidad autorizada | No cambiar inicio, menú ni nombre persistidos | Integración HTTP | Ejecutado para navegación; permisos operativos pendientes |
| USR-P06 | Identidad con `is_staff` o `is_superuser`, sin permiso de producto | Denegar según política técnica propuesta, si se aprueba | Política unitaria e integración HTTP | Planificado; política no aprobada |

### Controles de transición pendientes

La base anterior queda fuera de esta unidad: no se inspecciona, migra ni reinicia. `DJANGO_DB_NAME` selecciona `db_identidad.sqlite3` por defecto y rechaza la ruta del `db.sqlite3` anterior; las pruebas y comprobaciones usan `:memory:`. El procedimiento operativo del primer administrador y el historial al cambiar asignaciones siguen pendientes. No se reutilizan migraciones del proyecto hermano.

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
| Corrección HTTP | `python manage.py test cuentas.test_acceso cuentas.test_revocacion --verbosity 1` | Primer intento bloqueado por importación de `wraps` posterior a su uso; corregido. Ejecución posterior: 44 pruebas, OK, 0.575 s |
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

Anotar comando, entorno, fecha, salida resumida exacta, código de salida y casos pendientes. “Planificado”, “bloqueado” y “ejecutado” no son intercambiables. Identidad y acceso básico tienen evidencia dirigida; CRUD y autorización de operaciones siguen planificados. No se ejecutó servidor ni prueba de navegador; el acceso no se declara listo para producción.
