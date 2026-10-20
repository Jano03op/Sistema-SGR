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

## Navegador opcional: copia aislada y datos ficticios

La automatización está preparada y **el recorrido real pasó con Chromium 156.0.8078.4** sobre una copia aislada. Se verificaron los ocho controles del reporte y se inspeccionaron las dos capturas sintéticas. No modifica dependencias productivas ni `requirements.txt`.

### Preparar y ejecutar (PowerShell, desde la raíz)

Playwright 1.64.0 y Chromium ya fueron instalados localmente por el responsable. Para reproducir la preparación en otro entorno autorizado:

```powershell
$root = (Get-Location).Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $root 'odd/browser-binaries'
$env:PIP_CACHE_DIR = Join-Path $root 'odd/pip-cache'
$env:TEMP = Join-Path $root 'odd/installer-temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP, $env:PIP_CACHE_DIR | Out-Null
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts/browser_actividades.py --help
.\.venv\Scripts\python.exe scripts/browser_actividades.py
# Opcional: mostrar la ventana en vez de modo headless
.\.venv\Scripts\python.exe scripts/browser_actividades.py --headed
```

Usar la misma ruta absoluta `PLAYWRIGHT_BROWSERS_PATH` al instalar y ejecutar; el script usa por defecto `odd/browser-binaries` y nunca descarga navegadores. Estas carpetas deben permanecer ignoradas localmente, como `odd/browser-runs`. No ejecutar en paralelo con modificaciones de la base original: el hash debe permanecer estable.

### Evidencia y frontera de seguridad

| Aspecto | Contrato del ejecutor |
|---|---|
| Fuente | Solo `db_equipo_demo.sqlite3` en la raíz, sin seguir `DJANGO_DB_NAME`; ausente implica fallo, sin crearla. SQLite URI `mode=ro` y backup consistente, no copia ingenua de bytes. |
| Aislamiento | Cada ejecución crea `odd/browser-runs/<id>/runtime`, base copiada, medios y temporales propios; migra solo la copia y sirve WSGI en `127.0.0.1` con puerto efímero. No reutiliza servidor existente. |
| Usuarios | Funcionario y dos Delegados ficticios, delegaciones/cargo/ítem nuevos, contraseñas aleatorias privadas; no cambia cuentas del equipo. Fecha sintética 9000-01-01 sin solapar períodos copiados; falla si ese rango no está disponible. `Periodo.save` permite el período sintético sin cerrar los existentes; el formulario público de Actividad valida su fecha abierta. |
| Recorrido público | Login real, menús, registro PNG sintético, código normalizado, rechazo motivado, corrección, aprobación, historial de ambas decisiones y foto autorizada. Otra delegación no ve metadatos ni foto. Segundo registro pendiente: cerrar solo período sintético y comprobar aprobar/rechazar con HTTP 409 y campos/historial/bytes intactos. |
| ORM | Solo preparación sintética, cierre del período propio y aserciones finales; operaciones de producto mediante navegador y formularios reales. Huellas en memoria confirman conservación de filas preexistentes en la copia. |
| Red y artefactos | Bloquea destinos externos; conserva únicamente `history.png`, `closed-period.png` y `report.json` sanitizado (checks, versión, hashes de fuente, resultado y limpieza), nunca credenciales ni volcados de base. Capturas solo de delegación ficticia. |
| Cierre | Cierra Chromium, servidor, hilo y conexiones; elimina exclusivamente el runtime recién creado (incluidos copia/medios). Verifica SHA256 original también en fallo. Fallo de prueba, aislamiento o limpieza implica salida no cero. |

Las consultas, instantáneas, refrescos y el cierre del período durante Playwright se ejecutan mediante callbacks síncronos en un hilo dedicado, sin bucle asyncio. Cada callback materializa sus resultados y cierra sus conexiones Django en `finally` antes de terminar el hilo; no se desactivan las guardas async de Django. Las pruebas del ejecutor comprueban esta frontera y su limpieza también cuando falla el callback, sin necesitar Playwright.

El reporte es diagnóstico, no aprobación de publicación ni de producción. Revisar `success`, `source_unchanged`, `cleanup_confirmed` y todos los checks; una ejecución fallida puede conservar capturas parciales, nunca cuenta como prueba completa. El alcance es sintético: no acredita cuentas reales, SMTP, MySQL, accesibilidad, móvil ni Agenda.

### Ejecución observada y límites

- `.venv/Scripts/python.exe scripts/browser_actividades.py` → salida 0, recorrido real de 10 s, ocho comprobaciones aprobadas. Login, registro, búsqueda normalizada, imagen visible, rechazo/corrección/aprobación e historial, aislamiento de otra delegación y ambas decisiones con período cerrado (409) se ejecutaron mediante Chromium real.
- Evidencia local ignorada por Git: `odd/browser-runs/91a2f8cea3e54035b701455121df0cfd/report.json`, `history.png` y `closed-period.png`. Se inspeccionaron ambas capturas; contienen solo datos ficticios. Se bloquearon 39 solicitudes externas de Google Fonts y se usaron fuentes alternativas del sistema.
- `source_unchanged=true`, hashes originales antes/después idénticos y `cleanup_confirmed=true`: copia SQLite, medios y temporales eliminados; filas preexistentes de la copia conservadas durante el recorrido. Se retienen solo reporte y capturas.
- Primer intento: salida 1 por `SynchronousOnlyOperation`, después de login/registro/búsqueda/foto; limpieza y hash original confirmados. Se corrigió la frontera ORM con callbacks en hilo sin bucle y dos regresiones RED/GREEN. No se desactivaron las guardas de Django ni se presenta ese intento como aprobado.
- Pruebas de aislamiento/frontera del runner: seis aprobadas por el escritor y el verificador independiente; este último no repitió ni se atribuyó el recorrido real. Suite global final: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → **369 pruebas OK**, 105,192 s, salida 0. Las 367 de la primera versión son históricas, anteriores a dos regresiones nuevas.
- La aprobación nativa del incremento `93bf5dc` es histórica y no se aplica automáticamente a estos archivos nuevos. Publicación, merge a `main` y `Estetico/agenda` continúan siendo decisiones separadas.

Pruebas deterministas del ejecutor, sin importar Playwright ni abrir la base del equipo:

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
.\.venv\Scripts\python.exe manage.py test actividades.tests.test_browser_runner --verbosity 1
```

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
| `actividades.tests.test_navegacion` | Inicio HTTP de Funcionario/Delegado, enlaces canónicos y del portal, marcadores aún pendientes, Mi cuenta y salida por POST con CSRF para ambos roles. |
| `agenda` | Aritmética Decimal, evidencia aprobada dentro del período, catálogos históricos, promedio de topes individuales, perfiles por rol, Tubo acotado y metadatos del mismo queryset; sin identidades/contactos/fotos en globales, filtros malformados, POST rechazados, sesión revocada y consultas sin crecimiento por miembro. Ver [contrato del portal](agenda-integrada.md). |
| `actividades.tests.test_busqueda` | GET `actividades:buscar_codigo`: propias para Funcionario, delegación para Delegado; acceso requerido, 403 para otros roles y no divulgación de códigos ajenos. |
| `actividades.tests.test_browser_runner` | Seis pruebas sin navegador: backup SQLite independiente/read-only, misma ruta y fuente ausente rechazadas, ayuda sin efectos y callbacks ORM fuera del bucle con cierre de conexiones ante éxito/error. |
| `actividades.tests.test_periodo_cerrado` | Aprobar y rechazar con fecha sin período abierto: HTTP 409 y mensaje exacto, metadatos, historial y bytes intactos; reapertura y aprobaciones previas. No impone restricciones nuevas a cancelar o corregir. |
| `actividades.tests.test_integracion` | Recorrido HTTP con CSRF real: registro, fotos protegidas, permisos, rechazo/corrección/aprobación e historial; instantáneas completas ante entradas rechazadas. |
| `actividades` | Modelos, archivos, permisos por rol/delegación, registro, rechazo/corrección, aprobación e historial; incluye regresiones de decisiones obsoletas. |
| `cuentas.tests.test_config_correo` | Backend de consola por defecto, SMTP configurable y rechazo de configuración incompleta, sin conexiones externas. |

Los detalles originales de USR-U, USR-D, USR-A y USR-P, y la cronología completa, permanecen en el [snapshot histórico del plan](archivo/eva2/docs/plan-pruebas.md). No usar sus instrucciones antiguas como configuración actual.

## Portal integrado: alcance de la verificación

T3 incorpora pruebas HTTP y estructurales, no un recorrido visual. Ejecutar
`manage.py test agenda --verbosity 1` antes de la integración
`manage.py test agenda actividades indicadores organizacion cuentas --verbosity 1`,
con el entorno efímero documentado arriba. T4 ejecutó Chromium 156.0.8078.4
con bases nuevas sintéticas, sin copiar datos de equipo. Tras corregir el
selector ambiguo del segundo intento, la única ejecución adicional autorizada
pasó doce controles: cuatro roles en escritorio/móvil, asignación, entrega,
rechazo, corrección, aprobación, progreso, pauta y aislamiento de fotos y
agregados. Cierre y siguiente período abierto también quedaron comprobados.
Terminó con salida 1: la sonda esperaba 400 al asignar en período cerrado y
recibió 200, consistente con el renderizado de errores de esa vista; no alcanzó
a comprobar mensaje y ausencia de efectos. Esa prueba y la evaluación final
de consola quedaron pendientes en ese intento. Véanse cronología, comando,
reportes y capturas en [evidencia parcial de T4](agenda-integrada.md#evidencia-parcial-de-navegador-de-t4).
El padre inspeccionó cuatro muestras sin bloqueantes visuales; no certifica
accesibilidad. También reportó suite completa de 409 pruebas en 128,040 s,
salida 0, no repetida por la sonda.

Resultado vigente tras autorización explícita «si corrigela»: una ejecución
adicional del mismo comando terminó con **salida 0 y 14 controles aprobados**
en Chromium 156.0.8078.4. Conserva los doce anteriores y completa HTTP 200 con
error visible exacto «La fecha debe caer dentro de un período abierto.»,
instantáneas completas sin cambios de filas/asignaciones/secuencias/medios y
validación final de consola. Cero pageerrors o errores inesperados; solo
Google Fonts bloqueado y denegaciones de fotos comprobadas por URL/estado exactos.
Reporte y ocho capturas en `.git/portal-checks/browser-portal/final-1255dbaa813d/`.
Base/perfil/medios nuevos exclusivamente sintéticos; servidor y navegador
cerrados. Se preservan los intentos fallidos en el contrato enlazado. La prueba
funcional de navegador autorizada quedó aprobada, no acredita accesibilidad,
MySQL, SMTP ni preparación productiva; las capturas nuevas no se consideran
inspeccionadas por el mero hecho de guardarlas.

La navegación cambia intencionalmente los marcadores de perfil, tablero y Tubo,
sin reemplazar registro, asignación, validación, historial, pautas o períodos.
La prueba de Organización deja de esperar `#` para Períodos, que ya estaba
conectado en T2, y comprueba su destino HTTP. No se cambian los contratos de
negocio ni las aserciones de permisos de los flujos anteriores.

## Resultados observados y límites

### Integración remota actual: búsqueda y período cerrado

- RED: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_navegacion --verbosity 1`: 4 pruebas, 2 errores `KeyError` por «Buscar por código» ausente, salida 1; Mi cuenta/salida conservadas.
- GREEN: mismo comando, 4 pruebas OK (2,277 s), salida 0; ambos enlaces se siguen y responden 200.
- `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_busqueda actividades.tests.test_periodo_cerrado actividades.tests.test_decisiones actividades.tests.test_navegacion --verbosity 1`: 24 pruebas OK (10,953 s), salida 0. La ampliación del caso de período fija comportamiento integrado, sin RED artificial.
- Suite global del incremento: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → **363 pruebas OK**, 94,984 s, salida 0; base efímera creada y destruida. Verificación independiente: 33 pruebas focales y 3 pruebas adicionales en estado aislado pasan; `check` y `makemigrations --check --dry-run` sin incidencias.
- Diferencial contra `03a42ba`: salida, stdout y stderr idénticos para decisiones/corrección de período abierto, rechazo de instancia obsoleta y seis respuestas HTTP previas con parámetro `codigo`; se normalizan únicamente CSRF y el enlace nuevo de búsqueda. La base original conserva su SHA256; no se aplicaron migraciones ni cambios de usuarios sobre ella. Se retiró un archivo de prueba no rastreado creado accidentalmente por el verificador; árbol e índice quedaron limpios y la comprobación parental de búsqueda pasó 10 pruebas.
- Tras la evaluación inicial `reviewDue=false`, la revisión nativa explícitamente solicitada del incremento `93bf5dc` fue aprobada y acusada (`review-88476e687b56b2ab`), con avisos informativos no bloqueantes. Esa aprobación no cubre automáticamente la automatización agregada después. El candidato permanece en `integration/actividades-avance-remoto`, sin publicar ni incorporar en `main`; el recorrido Chromium sobre copia aislada ya pasó según la sección anterior. No se acredita MySQL ni producción.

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
