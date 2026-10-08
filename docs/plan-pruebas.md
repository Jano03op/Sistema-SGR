# Plan de pruebas y evidencia

Separar pruebas públicas, reglas puras e integración ORM/SQLite de autenticación y CRUD pendientes. No se declara porcentaje de cobertura ni seguridad HTTP sin ejecución verificable.

## Esqueleto: contrato inmediato

`EsqueletoPublicoTests` en `cuentas/tests.py` conserva sus cinco pruebas `SimpleTestCase`: prohíben consultas a base de datos por defecto. El cliente Django comprueba integración de rutas, vistas y plantillas, no un navegador ni autenticación de negocio. Otras clases del mismo archivo sí utilizan `TestCase` y una base efímera.

| Caso | Contrato del esqueleto |
|---|---|
| Reversión `cuentas:login` | `/login/` |
| Portada pública | HTTP 200, plantilla y enlace `/login/` |
| Página de login | HTTP 200, plantilla y navegación pública conectada |
| Aviso de maqueta | Texto “Autenticación no implementada” y formulario deshabilitado |
| Envío de credenciales ficticias | HTTP 405, sin redirección ni cookie de sesión autenticada |

El cliente de pruebas omite comprobación CSRF por defecto: el 405 prueba la restricción de métodos de la vista. En una petición real sin token CSRF, el middleware puede responder 403 antes de llegar a la vista; ninguno de esos resultados autentica al usuario.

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
| `EsqueletoPublicoTests` | 5 | Integración HTTP pública sin consultas; login deshabilitado |
| `ValidadoresIdentidadTests` | 7 | Unitarias puras con `SimpleTestCase`; sin persistencia |
| `IdentidadTests` | 39 | Metadatos, gestor y ORM/SQLite en memoria; no autorización HTTP |
| `CatalogosIdentidadTests` | 7 | Modelos y persistencia de Cargo/Delegacion; no CRUD HTTP |

Total dirigido observado: **58 pruebas**, sin omisiones ni saltos. Los subcasos no se cuentan como métodos adicionales. La clase pública conserva el mismo AST respecto de la base `49537a4`.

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
| USR-A01 | Correo y contraseña válidos de un usuario activo | Autenticar por correo cuando se implemente el login | Planificado |
| USR-A02 | Credenciales válidas de un usuario inactivo | Denegar autenticación; no crear una sesión autenticada | Planificado |
| USR-A03 | Contraseña incorrecta o correo desconocido | Denegar autenticación | Planificado |
| USR-A04 | Desactivar o cambiar asignaciones con una sesión abierta | Resultado pendiente de política de revocación de sesiones | Planificado; decisión pendiente |

### Autorización: casos negativos y límites

La política podrá probarse con unidades puras si se separa de HTTP; el acceso efectivo a rutas u operaciones requerirá integración HTTP. Ningún caso demuestra seguridad antes de existir controles en servidor.

| ID | Caso | Resultado esperado | Nivel previsto | Estado |
|---|---|---|---|---|
| USR-P01 | Delegado/Funcionario intenta operar sobre otra delegación | Denegar, incluso con identificadores manipulados | Política unitaria e integración HTTP | Planificado |
| USR-P02 | Usuario anónimo intenta una operación protegida | Impedir acceso; respuesta concreta según contrato HTTP futuro | Integración HTTP | Planificado |
| USR-P03 | Superadmin/Coordinador sin delegación intenta una operación no permitida a su rol | Denegar; el valor vacío y el alcance global no conceden la operación | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P04 | Usuario intenta una operación permitida a su rol y ámbito | Permitir solo tras confirmar el permiso concreto | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P05 | Cambiar el rol de menú en sesión sin cambiar la identidad autorizada | No ampliar permisos en servidor | Integración HTTP | Planificado |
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

Comprobar también `git diff --check` exclusivamente sobre los trece archivos de la unidad. Registrar las salidas finales en la entrega y en el documento de tarea gestionado por la sesión principal; esta tabla no anticipa resultados que aún no se han observado al editarla. No modificar fuentes ni documentos después de esas comprobaciones.

## Registro de cada ejecución

Anotar comando, entorno, fecha, salida resumida exacta, código de salida y casos pendientes. “Planificado”, “bloqueado” y “ejecutado” no son intercambiables. La identidad tiene evidencia dirigida; autenticación, revocación de sesiones, autorización HTTP y CRUD siguen planificados. No se ejecutó servidor ni prueba de navegador.
