# Plan de pruebas y evidencia

Cuentas está listo para uso local dentro del alcance implementado: acceso/salida, CRUD autorizado de usuarios, perfil y contraseña propios, y recuperación con correo configurable. Esto no acredita preparación productiva. Ejecutar las pruebas en SQLite efímero y distinguir resultados observados de comprobaciones pendientes. Este plan orienta la selección; las [fichas académicas](fichas-pruebas-cuentas.md) conservan su formato docente y evidencia individual.

## Ejecutar desde la raíz

Preparar el entorno siguiendo el [README](../README.md). En una terminal separada del servidor:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
.\.venv\Scripts\python.exe manage.py test cuentas.tests organizacion --verbosity 1
.\.venv\Scripts\python.exe manage.py test --verbosity 1
```

Django crea, migra y destruye la base de pruebas efímera. No usar `--keepdb`, servidor ni bases locales para esta verificación. No ejecutar `migrate` sobre la base del equipo. Para una selección dirigida, sustituir `cuentas.tests organizacion` por la etiqueta de módulo o clase de la matriz.

Las comprobaciones complementarias, también con el entorno anterior, son:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

Estos comandos son reproducibles, no resultados de esta reorganización. La selección y el predeterminado de base se explican en el README; los contratos de integración están en [desarrollo](desarrollo.md) y los datos y permisos en [arquitectura](arquitectura.md).

## Mapa de cobertura automatizada

Las etiquetas siguientes permiten localizar las reglas sin mantener aquí otra copia de cada caso. `cuentas.tests.` es el prefijo de los módulos de Cuentas; Organización usa sus etiquetas completas.

| Etiqueta de selección | Reglas y fronteras |
|---|---|
| `cuentas.tests.test_identidad` | `EsqueletoPublicoTests`: rutas públicas, plantillas, formulario funcional y credenciales ficticias rechazadas. `ValidadoresIdentidadTests` e `IdentidadTests`: USR-U01–U08 y USR-D01–D08, roles, asignaciones, normalización, gestores, contraseñas, restricciones, `update_fields` y protección de referencias. |
| `organizacion.tests` | `CatalogosIdentidadTests`: Cargo/Delegacion, nombre requerido, máximo 150 y repetidos permitidos. |
| `cuentas.tests.test_acceso` | `AccesoBasicoTests`: USR-A01–A03, login/salida, CSRF real, rotación, navegación de cuatro roles y seguridad de `next`. |
| `cuentas.tests.test_revocacion` | `RevocacionSesionTests`: USR-A04, hash y versión de sesión, desactivar/reactivar, guardados obsoletos y parciales, CAS, escrituras masivas protegidas y rollback. |
| `cuentas.tests.test_permisos` | `PruebasPermisos` y `ContratoNombreAdministrador`: autoridad persistida, cuatro roles, rechazo de `Superadmin`, campos y formularios del rol vigente. |
| `cuentas.tests.test_formularios_usuario` | `PruebasFormulariosUsuario`: campos explícitos, normalización, contraseñas, asignaciones, referencias y errores de campos excluidos. |
| `cuentas.tests.test_crud_usuarios` | `PruebasCrudUsuarios` y `PruebasConcurrenciaAdministrativa`: USR-P02–P06 para usuarios; HTTP/CSRF, búsquedas, guardas, último administrador, sesiones, referencias históricas, conflictos y servicios. |
| `cuentas.tests.test_migracion_rol` | `MigracionRolTests`: ida/vuelta de 0002 a 0003, restricciones y conservación de campos, FK, M2M y registros históricos. |
| `cuentas.tests.test_contratos` | Campos compartidos, orden, instantánea completa, mutaciones, exclusión de identidad, objetos compartidos, campos privados y dependencia servicios-formularios. |
| `cuentas.tests.test_preparacion_equipo` y `organizacion.test_catalogos_demo` | Catálogos vacíos/parciales, avisos y altas/ediciones; confirmación y DEBUG, creación/reutilización, duplicados, rollback y esquema ausente. |
| `cuentas.tests.test_mi_cuenta` | Perfil propio sin escrituras ni autoridad por identificadores enviados; contraseña, campos forjados, CSRF, sesiones, actor persistido, rollback y traducción española con restauración por solicitud, incluso con excepciones y solapamiento. |
| `cuentas.tests.test_mensajes_login` | Correo obligatorio y válido, límite 254/255, caracteres nulos, mensajes españoles, asociaciones accesibles, error genérico, continuidad de correo/`next` y contraseña exacta. |
| `cuentas.tests.test_recuperacion` | Recuperación, tokens, contraseña y sesiones; consultar el comportamiento y límites en [recuperación/SMTP](recuperacion-contrasena.md). |
| `cuentas.tests.test_config_base` | Selección aislada de base y contrato del predeterminado `db_equipo_demo.sqlite3`, con precedencia del entorno y protección de la base anterior. |
| `actividades.tests.test_navegacion` | Inicio HTTP de Funcionario/Delegado, seis enlaces operativos (incluida búsqueda por código en ambos menús), marcadores pendientes, Mi cuenta y salida por POST con CSRF para ambos roles. |
| `actividades.tests.test_busqueda` | GET `actividades:buscar_codigo`: propias para Funcionario, delegación para Delegado; acceso requerido, 403 para otros roles y no divulgación de códigos ajenos. |
| `actividades.tests.test_periodo_cerrado` | Aprobar y rechazar con fecha sin período abierto: HTTP 409 y mensaje exacto, metadatos, historial y bytes intactos; reapertura y aprobaciones previas. No impone restricciones nuevas a cancelar o corregir. |
| `actividades.tests.test_integracion` | Recorrido HTTP con CSRF real: registro, fotos protegidas, permisos, rechazo/corrección/aprobación e historial; instantáneas completas ante entradas rechazadas. |
| `actividades` | Modelos, archivos, permisos por rol/delegación, registro, rechazo/corrección, aprobación e historial; incluye regresiones de decisiones obsoletas. |
| `cuentas.tests.test_config_correo` | Backend de consola por defecto, SMTP configurable y rechazo de configuración incompleta, sin conexiones externas. |

Los detalles originales de USR-U, USR-D, USR-A y USR-P, y la cronología completa, permanecen en el [snapshot histórico del plan](archivo/eva2/docs/plan-pruebas.md). No usar sus instrucciones antiguas como configuración actual.

## Resultados observados y límites

### Integración remota actual: búsqueda y período cerrado

- RED: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_navegacion --verbosity 1`: 4 pruebas, 2 errores `KeyError` por «Buscar por código» ausente, salida 1; Mi cuenta/salida conservadas.
- GREEN: mismo comando, 4 pruebas OK (2,277 s), salida 0; ambos enlaces se siguen y responden 200.
- `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_busqueda actividades.tests.test_periodo_cerrado actividades.tests.test_decisiones actividades.tests.test_navegacion --verbosity 1`: 24 pruebas OK (10,953 s), salida 0. La ampliación del caso de período fija comportamiento integrado, sin RED artificial.
- Suite global del incremento: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → **363 pruebas OK**, 94,984 s, salida 0; base efímera creada y destruida. Verificación independiente: 33 pruebas focales y 3 pruebas adicionales en estado aislado pasan; `check` y `makemigrations --check --dry-run` sin incidencias.
- Diferencial contra `03a42ba`: salida, stdout y stderr idénticos para decisiones/corrección de período abierto, rechazo de instancia obsoleta y seis respuestas HTTP previas con parámetro `codigo`; se normalizan únicamente CSRF y el enlace nuevo de búsqueda. La base original conserva su SHA256; no se aplicaron migraciones ni cambios de usuarios sobre ella. Se retiró un archivo de prueba no rastreado creado accidentalmente por el verificador; árbol e índice quedaron limpios y la comprobación parental de búsqueda pasó 10 pruebas.
- La aprobación nativa anterior es histórica y corresponde solo a `03a42ba`. La evaluación del incremento indicó `reviewDue=false`; no se inició ni se atribuye aprobación nativa actual. El candidato permanece en `integration/actividades-avance-remoto`, sin publicar ni incorporar en `main`. Recorrido visual bloqueado por falta de navegador automatizable: requiere prueba humana o habilitar esa capacidad. No se acredita navegador, MySQL ni producción.

### Integración de Actividades (2026-10-17, histórica)

Entorno: `.venv/Scripts/python.exe`, Django 6.1.2/Pillow 12.3.0, `DJANGO_DB_NAME=:memory:`, `DJANGO_DEBUG=1` y `PYTHONDONTWRITEBYTECODE=1`.

- RED antes de editar los menús: `manage.py test actividades.tests.test_navegacion --verbosity 1`, 4 métodos, 4 fallos de subcasos por enlaces `#` en lugar de las rutas solicitadas, salida 1. Las dos regresiones de Mi cuenta/salida pasaron.
- GREEN con el mismo comando: 4 pruebas OK (2,363 s), salida 0; sigue los enlaces desde `/cuentas/inicio/` y comprueba destinos HTTP 200.
- Suite de Actividades posterior: `manage.py test actividades --verbosity 1`, **74 pruebas OK** (56,121 s), salida 0, base efímera creada y destruida. No es la suite global del proyecto ni acredita navegador, MySQL o aprobación independiente.
- Diferencial HTTP contra `72842aa`: misma fixture para ambos roles y base en directorio temporal dentro de `odd/`, eliminado al terminar. Ambos inicios devuelven 200; normalizando solo tokens CSRF, el HTML difiere únicamente en los cuatro `href` solicitados (salida 0). No se incorporan pruebas que lean historial Git.
- La evidencia anterior de 70 pruebas pertenece a T1 (2026-10-17), antes de estos cuatro métodos y de la integración final; no sustituye este resultado.

### Verificación independiente de Actividades y regresión persistida (2026-10-17)

- Evidencia histórica en `30cb096`: suite global **344 pruebas OK**, 82,990 s, salida 0. Suite final tras añadir la regresión: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → **345 pruebas OK**, 84,500 s, salida 0; base efímera creada y destruida.
- El verificador independiente migró una copia aislada de la base: solo `actividades.0001_initial` y `0002_evidencia_validacion`. Conservó las huellas de ocho tablas preexistentes y los ocho usuarios; el SHA256 de la base original no cambió. No se migró la base del equipo.
- Pasaron el flujo HTTP completo con CSRF y una carrera con dos conexiones SQLite de archivo, repetida dos veces: una decisión aceptada, un `ValidationError` y una fila de historial. No acredita multiproceso general, MySQL ni navegador.
- Regresión persistida sin modificar producto: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_integracion --verbosity 1` → **1 prueba OK**, 3,288 s, salida 0; base efímera creada y destruida. Reutiliza fixtures sintéticas y limpia sus imágenes temporales. No hubo RED conductual nuevo: fija comportamiento ya implementado y verificado, sin romper código deliberadamente.
- Entrega verificada para integración local en `main`, sin push. La evaluación nativa indicó `reviewDue=false`: no se inició revisión ni se atribuye aprobación nativa. No hay acreditación visual ni productiva. Agenda queda excluida.

### Cierre local anterior de Cuentas

- Suite completa del cierre local: **248 pruebas, OK**, en 25,201 s, con `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`, mediante `.venv/Scripts/python.exe manage.py test --verbosity 1` (salida 0). El ejecutor creó y destruyó la base efímera; no modificó datos locales.
- Verificación focal del cierre local: **38 pruebas, OK**, con `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`, mediante `.venv/Scripts/python.exe manage.py test cuentas.tests.test_recuperacion cuentas.tests.test_mi_cuenta cuentas.tests.test_config_base cuentas.tests.test_config_correo --verbosity 1` (salida 0). Con el mismo entorno, `manage.py check` no encontró problemas y `manage.py makemigrations --check --dry-run` no detectó cambios (ambos salida 0).
- Las correcciones verificadas son el predeterminado de base local y el renderizado de traducciones españolas en recuperación. No se afirma merge, despliegue ni revisión de seguridad del candidato actual.
- Las dos fichas conservan su propia referencia de código, comando y resultado observado de dos métodos; no se completan a partir de la cifra global.
- Reglas puras usan `SimpleTestCase`; ORM, restricciones y HTTP usan SQLite efímero y el cliente Django. Los subcasos no son métodos adicionales. No se declara porcentaje de cobertura.
- MD5 está limitado a clases de prueba mediante `override_settings`; no acredita resistencia criptográfica ni cambia el hasher de la aplicación.
- La carrera administrativa usa dos conexiones SQLite reales con tiempos acotados; no demuestra multiproceso, bloqueos de fila de MySQL ni todas las intercalaciones. Fallos inyectados y rollback no sustituyen concurrencia real.

## Pendientes y evidencia manual

Reporte manual del usuario: «funciona, pero en la pantalla de cambiar contraseña salen en ingles los requisitos de la clave». Motivó la corrección de idioma; no constituye prueba independiente de navegador ni de entrega SMTP autenticada. La regresión automatizada comprueba requisitos, etiquetas y errores españoles, restauración del idioma y ausencia de cambios de cuenta ante entradas inválidas.

| Pendiente | Qué falta acreditar |
|---|---|
| USR-D04 | Caso SQL negativo de FK; la validación ORM no lo sustituye. |
| USR-P01 y operaciones de otros módulos | Actividades tiene pruebas HTTP de aislamiento/permisos y verificación independiente; el incremento remoto pasó 363 pruebas y conserva pendiente el recorrido visual antes de decidir su publicación. No extrapolar a Agenda ni otros módulos; USR-P03–P04 solo están cubiertos para usuarios. |
| Item, Periodo y Meta | Requeridos/pertenencia a cargo; orden y solapamiento de fechas acordado; objetivo positivo, pesos y suma 100 al completar. |
| Transiciones e historial | Historial nuevo al cambiar asignaciones y efectos de negocio aún pendientes; no inferirlos de la revocación por estado. |
| Política de acceso | Expiración, recordar sesión y límites de intentos no adoptados; no se prueban los antiguos valores de 30 min/8 h/5 por cuenta/50 por IP en 15 min. |
| Navegador y accesibilidad | Recorrido visual y anuncio por lector de pantalla; el cliente HTTP no los demuestra. |
| SMTP y despliegue | Entrega real, abuso y enumeración temporal; MySQL, servidor y producción sin verificar. Conservar las advertencias de la guía SMTP. |

No hay aprobación productiva ni revisión de seguridad acreditada por estos resultados. Los acuerdos pendientes de EVA 2 se consultan en arquitectura, no se resuelven con una suite verde.

## Dónde registrar evidencia

Registrar en la tarea o entrega del equipo el comando exacto, selección, entorno sin secretos, fecha real, resumen observado, código de salida y pendientes. Distinguir «esperado», «ejecutado», «planificado» y «bloqueado»; no anticipar resultados ni copiar cronologías al plan activo.

Para la entrega docente, completar responsable y fecha reales en las [fichas existentes](fichas-pruebas-cuentas.md), sin atribuirles navegador, CSRF u otras garantías que no verifican. No publicar contraseñas, enlaces de recuperación, bases ni capturas con datos sensibles. El cierre local ejecutó las comprobaciones aisladas indicadas arriba; no aplicó migraciones sobre datos locales ni inició servidor.
