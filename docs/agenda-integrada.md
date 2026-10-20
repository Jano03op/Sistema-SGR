# Agenda integrada: consulta por rol (antes «portal»)

> **Cambio de nombre.** Esta app se llamaba `portal`; ahora es `agenda` (rutas bajo `/agenda/`, nombres de ruta `agenda:`,
> plantillas en `templates/agenda/`, estáticos en `agenda/static/agenda/`). Su contrato no cambió: sigue siendo de solo
> lectura y sin modelos. Donde este documento diga «portal», léase «agenda». Las rutas de las sondas guardadas en
> `.git/portal-checks/` conservan su nombre original.

El portal adapta el diseño validado de `3b95112` (perfil, tarjetas, medidor,
barras y tabla del Tubo) sin importar sus modelos. **Actividad, Evidencia y
Validacion de Actividades son la única fuente de actividad y aprobación.**
No está validado para producción. El recorrido sintético de T4 pasó en Chromium
real, incluido rechazo en período cerrado sin efectos y evaluación de consola.
Hay inspección visual parental de cuatro muestras, no certificación de accesibilidad.

## Acceso rápido

1. Entrar por `/cuentas/inicio/`: conserva las operaciones anteriores y agrega
   enlaces al portal. `/agenda/` dirige al inicio correspondiente al rol.
2. Elegir el período abierto o uno histórico desde el selector de cada pantalla.
3. Usar los enlaces canónicos para registrar, entregar evidencia, asignar,
   validar, revisar historial, configurar pautas o gestionar períodos.

| Rol | Pantallas de consulta | Límite |
|---|---|---|
| Funcionario | Mi perfil y El Tubo | Actividades propias; Tubo solo las marcadas `ingresa_agenda` |
| Delegado | Tablero, detalle de Funcionario y El Tubo | Solo su delegación; detalle exige rol Funcionario |
| Coordinador | Delegaciones, detalle por cargo y El Tubo | Solo agregados; sin filas individuales, contactos ni fotos |
| Administrador | Resúmenes globales, Tubo agregado y panel de enlaces | Mismo límite de consulta; usuarios/Organización/períodos conservan autorización propia |

El detalle del Delegado enlaza asignación, validación actual, historial y pautas.
Esos destinos mantienen sus selectores y permisos existentes; no se convierten
en operaciones distintas ni reciben autoridad desde el portal.

## Cálculo y períodos

- El avance cuenta únicamente actividades con **evidencia actualmente aprobada**,
  cuya fecha está entre inicio y fin del período, inclusive. Historial de una
  aprobación anterior no sustituye el estado actual. No hay estados ficticios
  persistidos en Actividad ni sincronización con tablas auxiliares.
- Meta individual = objetivo de la pauta / Funcionarios activos del cargo y
  delegación. Porcentaje del ítem = mínimo de 100 y avance / meta × 100;
  meta cero produce cero. Ponderado = porcentaje × peso / 100.
- El total individual suma ponderados. Cargo y delegación promedian los totales
  individuales, **después** de aplicar cada tope, no el avance agregado antes
  del tope. Los grupos vacíos dan cero. Se usa Decimal, sin flotantes.
- Ejemplo del origen: 214/270 muestra 79%; con peso 25 aporta 19,81.
  Semáforo fijo: verde desde 80, ámbar desde 60, rojo debajo; compara el entero
  redondeado a mitad hacia arriba, igual que el porcentaje mostrado.
- Sin período abierto ni selección histórica se muestra aviso y avance vacío,
  nunca todo el historial. Identificadores malformados dan 400 y períodos
  inexistentes 404. Un período invertido o solapado se rechaza con 400 incluso
  si fue insertado omitiendo validación de negocio.
- Las lecturas preservan ítems y catálogos inactivos ligados a pautas históricas.
  No ofrecen destinos nuevos de escritura: los formularios T1/T2 siguen
  excluyendo catálogos inactivos. Editar una meta actual no reasocia ítems ni
  modifica la meta de un período cerrado.

## Fronteras de implementación

| Archivo | Responsabilidad |
|---|---|
| `agenda/cumplimiento.py` | Aritmética pura y filas de resultado; sin ORM |
| `agenda/selectores.py` | Alcance, período y lecturas en lote; agregados globales sin identidades en sus salidas |
| `agenda/views.py` | Roles, GET y composición de respuesta |
| `agenda/presentacion.py`, plantillas y filtros | Contexto de período y formato visual; sin escrituras |

Se reutiliza `actividades.permisos.exigir_roles`, incluida la limpieza de
sesiones revocadas. Las consultas de avance en lote reproducen el contrato
`Actividad.aprobadas_de`: mismo funcionario/ítem, estado aprobado y límites de
fecha. Así no se consulta por cada persona y cada ítem. No se agregan
repositorios genéricos, modelos, migraciones ni servicios de escritura.

En El Tubo, primero se restringe rol, período y marca de agenda; **ese mismo
queryset** origina opciones de ítem, estado y Funcionario. Los filtros solo
reducen ese alcance. Los roles globales no reciben selector de Funcionario y
su envío manual se rechaza. No se incrustan filas individuales ocultas,
atributos de datos, JSON ni enlaces de imágenes en los resúmenes globales.

Las fotos siguen exclusivamente en `actividades:archivo_evidencia`: dueño o
Delegado de su delegación. Marcar agenda no las vuelve públicas. Coordinador y
Administrador siguen recibiendo 403 en ese endpoint; no existe un nuevo
endpoint de imágenes en Portal. Todas las rutas del portal son GET; POST no
muta y devuelve 405 al rol permitido o 403 al no autorizado.

## Controles del origen deliberadamente ausentes

No se importan campana/lectura de avisos, confirmación de compromisos,
parámetros de umbral, sembrador demo ni controles de edición, desactivación,
retiro del Tubo o validación que dependían de `portal.Actividad`. No existe una
operación canónica autorizada equivalente para esos controles. El Tubo es una
consulta de la marca existente; no incorpora un nuevo interruptor de escritura.
No se carga el JavaScript del origen que invocaba esas operaciones.

Se conservan nombres familiares de vistas (`perfil`, `dashboard`,
`funcionario_detalle`, `delegaciones`, `delegacion_detalle`, `panel_admin`,
`tubo`) y las rutas previas de Actividades, Indicadores y Cuentas.
Los marcadores de otras funciones pendientes siguen siendo marcadores.

## Verificación reproducible

Con `PYTHONDONTWRITEBYTECODE=1`, `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`:

```text
.venv/Scripts/python.exe manage.py test agenda --verbosity 1
.venv/Scripts/python.exe manage.py test agenda actividades indicadores organizacion cuentas --verbosity 1
.venv/Scripts/python.exe manage.py makemigrations --dry-run --check
.venv/Scripts/python.exe manage.py check
```

`agenda/tests.py` comprueba ejemplos aritméticos, límites de fechas, decisiones
canónicas, agregados consistentes, catálogo histórico, navegación, roles,
revocación, ausencia de datos centinela en HTML/opciones, rutas deliberadamente
ausentes y fotos protegidas. Compara también el número de consultas al crecer
el equipo. Son pruebas HTTP/SQLite y estructura HTML, no navegador ni MySQL.

### Evidencia parcial de navegador de T4

Cronología de intentos anteriores; el resultado vigente aprobado se registra
más abajo en «Ejecución adicional autorizada por el usuario».

Comando local autorizado:
`PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe .git/portal-checks/browser-portal/probar.py`.
No es un ejecutor distribuido ni requiere instalar dependencias.

- Chromium 156.0.8078.4 ejecutó login real y navegación al portal de los cuatro
  roles con SQLite **nueva y exclusivamente sintética**, migraciones canónicas,
  `DEBUG=False`, estáticos servidos y servidor WSGI propio en puerto efímero.
  No se abrió ni copió la base del equipo o preview.
- Pasaron ocho controles de entrada: cuatro roles en 1365×900 y 390×844,
  contenido principal visible, hoja local presente, sin respuestas CSS locales
  fallidas ni desbordamiento horizontal de página. No aparecieron centinelas
  personales ajenos; las entradas globales no incluyeron identidad del
  Funcionario sintético ni enlaces al archivo de evidencia. No se observaron
  `pageerror` hasta el punto de parada. No acredita todas las rutas globales.
- Capturas sintéticas locales en `.git/portal-checks/browser-portal/`:
  `{funcionario,delegado,coordinador,administrador}-{desktop,mobile}.png`.
  El padre inspeccionó Funcionario, Delegado y Administrador en escritorio y
  Coordinador móvil: contenido renderizado y ajuste responsivo visibles, sin
  bloqueantes visuales en esas muestras. No equivale a auditar todas las
  capturas ni a certificar accesibilidad.
- Segundo intento, **parcial, salida 1**: dos enlaces legítimos «Asignar
  actividad» hicieron ambiguo el selector entre navegación y contenido. Ese
  intento no ejecutó el recorrido operativo; no demuestra un defecto de aplicación.
- Primer intento: salida 1 por `SynchronousOnlyOperation` durante migración;
  se corrigió la preparación ORM ejecutándola en hilo dedicado. El segundo
  intento alcanzó las ocho entradas y se detuvo por el selector indicado.
  Ambos cerraron Chromium; el segundo también cerró servidor e hilo.
  `report.json` en el directorio raíz de la sonda conserva el segundo diagnóstico.
- Única ejecución adicional autorizada por el padre: enlaces operativos acotados
  a `main`, destinos comprobados, perfil/SQLite/medios nuevos en
  `.git/portal-checks/browser-portal/final-abe180214981/`. Chromium
  156.0.8078.4 pasó doce controles: las ocho entradas y el flujo público de
  asignación → entrega PNG → rechazo motivado → corrección → aprobación,
  historial persistido de ambas decisiones y avance 50% en perfil/tablero;
  foto ajena 404; pauta editada a objetivo 4/peso 60 más otra meta peso 40,
  conservando aprobación y recalculando ambos avances a 15%; resúmenes globales,
  detalle de delegación y Tubo sin identidades/contactos/fotos centinela, con
  fotos 403 para Coordinador/Administrador. Las operaciones aceptadas tuvieron
  POST 302 y se comprobaron efectos visibles y persistidos.
- También se ejecutaron los formularios administrativos de cierre y creación
  del siguiente período abierto no solapado (POST 302), con encabezado visible
  y estados persistidos `[cerrado, abierto]` comprobados.
- Resultado del tercer intento **parcial, salida 1**: al intentar asignar en el período
  cerrado, la sonda esperaba HTTP 400 y recibió 200. `asignar` en
  `actividades/views.py` renderiza errores de formulario con 200; la expectativa
  400 de la sonda no está respaldada por esa vista. No se modificó la aserción
  ni se reintentó. Al detenerse antes de comprobar mensaje y contadores, no
  acredita todavía el rechazo sin efectos. No demuestra aceptación indebida
  ni un defecto del producto. Falta además el cierre de la evaluación de
  errores de consola; no hubo `pageerror` observado hasta la parada.
- Reporte final y ocho capturas nuevas: directorio `final-abe180214981/`,
  nombres de captura iguales a los anteriores y `report.json` con diagnóstico.
  Servidor, hilo y Chromium cerrados. La suite completa fue reportada por el
  padre: 409 pruebas, 128,040 s, salida 0; no se repitió en esta sonda.
- La base, perfil, medios y temporales sintéticos permanecen exclusivamente en
  el directorio ignorado autorizado. No contiene datos de equipo; no publicar
  esos artefactos. En ese intento faltó completar la aserción del período cerrado
  y la evaluación de consola; accesibilidad, MySQL, SMTP y producción no acreditados.

### Ejecución adicional autorizada por el usuario

Tras «si corrigela», se corrigió exclusivamente la expectativa de la sonda y
se ejecutó **una vez** el mismo comando autorizado: **salida 0, 14 controles
aprobados**, Chromium 156.0.8078.4. No cambió ningún fuente de aplicación.

- Se repitieron y aprobaron los doce controles anteriores: cuatro roles en
  escritorio/móvil, flujo completo de evidencia, progreso 50%/15% y aislamiento
  poblado de agregados/fotos. Se comprobaron también los formularios de cierre
  y siguiente período abierto no solapado, con POST 302 y efectos persistidos.
- La asignación con fecha cerrada respondió **HTTP 200** con el error visible
  exacto: «La fecha debe caer dentro de un período abierto.». La sonda comparó
  todas las columnas y filas de Actividad, Evidencia, Validacion, Item, MetaItem
  y Periodo, asignaciones, secuencias SQLite y hashes de archivos de medios,
  mediante el adaptador ORM en hilo dedicado. Estado idéntico antes/después:
  SHA256 `ec0af7043ba472ffa885ceefda1187ea01f779dfe45680af30be54b661f8ffc9`.
  Se conservaron 2 actividades, 2 evidencias, 2 decisiones, 3 ítems, 2 metas,
  2 períodos, 1 asignación, 14 secuencias y 3 archivos; sin altas ni cambios.
- Cero `pageerror`, cero errores inesperados de consola y ningún fallo CSS
  local. Los errores HTTP observados coincidieron exactamente por URL/estado
  con foto ajena 404 y dos denegaciones globales 403. Los errores externos
  `ERR_FAILED` correspondieron únicamente a la URL exacta de Google Fonts
  bloqueada por la sonda (72 solicitudes); se usaron fuentes alternativas.
- Evidencia vigente: `.git/portal-checks/browser-portal/final-1255dbaa813d/report.json`
  (`success=true`, servidor/hilo y navegador cerrados). Ocho capturas hermanas:
  `{funcionario,delegado,coordinador,administrador}-{desktop,mobile}.png`.
  La base, perfil y medios son nuevos y sintéticos, exclusivamente dentro de
  ese directorio ignorado; no se abrió ni copió equipo/preview ni se instaló nada.
- La suite parental de 409 pruebas, 128,040 s y salida 0 es evidencia atribuida,
  no repetida aquí. La inspección parental de cuatro capturas anteriores sigue
  siendo una muestra visual: no aprobación automática de capturas nuevas,
  accesibilidad, SMTP, MySQL o producción. No quedan comprobaciones pendientes
  del recorrido sintético autorizado; el cierre de T4 corresponde al padre.

### Evidencia observada de T3

- Prueba focal: 19 pruebas aprobadas; integración de los cinco módulos: 409
  aprobadas, ambas con salida 0 y SQLite efímero creado y destruido.
- `makemigrations --dry-run --check`: sin cambios; `check`: sin incidencias;
  ambos con salida 0. Portal no agrega modelos ni migraciones.
- Diferencial efímero contra `38f9d03`: 119 sondas idénticas tras normalizar
  únicamente navegación/aviso autorizados y CSRF volátil; conserva respuestas
  de permisos, datos, decisión aprobada e historial. Ambos procesos terminan
  con salida 0 y stdout/stderr coincidentes. No se incorpora la sonda al código
  de pruebas ni se abre una base de equipo o preview.
- La primera integración falló en cuatro subcasos que buscaban el texto antiguo
  del aviso; se aclaró también qué funciones siguen sin implementar. Una
  ampliación de instantáneas tuvo un error de prueba `pk`/`id`, corregido antes
  del resultado final. El primer diferencial requería normalizar los cambios
  de navegación también en respuestas 403; no se normalizaron sus permisos.
