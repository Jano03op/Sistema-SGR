# Seguimiento de solicitudes futuras

Esta guía describe el comportamiento implementado. La primera entrega incorpora [límite diario](cupo-diario.md), guardado con o sin Tubo y retiro del listado. La ampliación aplica el [cierre semanal de cargas originales](ingreso-funcionario.md) y el [tope del 120% por ítem](limite-cumplimiento.md). La nueva decisión independiente de puntaje de los [requisitos de octubre de 2026](requerimientos-octubre-2026.md) sigue pendiente.

Las solicitudes mantienen contacto, junta de vecinos, fecha límite, responsable y avances sin registrar actividades cumplidas. Solo el responsable y el delegado de su delegación pueden abrir sus detalles o fotos; los roles globales no tienen acceso a esos datos.

## Pestañas del Tubo

| Pestaña GET | Contenido |
| --- | --- |
| `seccion=tubo` · **Tubo** | Solicitudes y sus plazos de seguimiento. |
| `seccion=realizadas` · **Realizadas y aprobadas** | Actividades con `ingresa_agenda` y evidencia aprobada. Es un filtro de lectura: no elimina ni modifica registros. |
| `seccion=mis` · **Mis actividades** | Solo para Funcionario: sus actividades con o sin Tubo, sin evidencia, pendientes, rechazadas o aprobadas, dentro del período y cargo seleccionados. **Agregar actividad** abre el registro existente. |

Cada enlace carga únicamente el conjunto activo, sin precargar las otras pestañas. Los filtros y paginadores GET conservan la sección; cambiar de pestaña reinicia sus filtros. Sin `seccion`, los filtros históricos antiguos abren Realizadas y aprobadas; de lo contrario se abre Tubo. Una sección desconocida o Mis actividades para otro rol responde HTTP 400. Las pestañas funcionan sin JavaScript y no amplían permisos: el Funcionario consulta su delegación, pero solo abre sus propios detalles y fotos; el Delegado conserva sus accesos y los roles globales solo reciben agregados.

El resumen empieza **cerrado**. Presionar una descripción lo abre; presionar la misma lo cierra y otra cambia su contenido. **Cerrar resumen** o Escape desde el resumen o la selección lo cierran y devuelven el foco al botón elegido. Alternar el resumen no consulta el backend. La comprobación visual y de teclado en navegador queda a cargo del orquestador.

## Campos municipales opcionales

Ambos ingresos de solicitudes (Delegado y fecha futura del Funcionario) conservan **Territorio** y **Área / persona** como texto libre de hasta 200 caracteres. **Origen** admite vacío, **Interna municipal** (`interna_municipal`) o **Externa de la comunidad** (`externa_comunidad`). Un origen inválido muestra errores sin consumir cupo ni crear registros. Los tres campos son opcionales: se almacena cadena vacía y el detalle autorizado muestra **Sin informar**. La migración 0007 es aditiva, sin inferir datos históricos ni integrar catálogos. Para actividades realizadas estos campos futuros están deshabilitados y no cambian el ingreso previo.

### Contrato de filtros para la presentación

Los filtros de solicitudes son independientes del período histórico y se combinan con cargo, estado y plazo:

| Parámetro GET | Comportamiento |
| --- | --- |
| `solicitud_busqueda` | Descripción o contacto contiene el texto; código completo `SOL-000001` o identificador numérico exacto. |
| `solicitud_funcionario` | Responsable presente en el listado autorizado del cargo seleccionado. |
| `solicitud_territorio` | Territorio contiene el texto. |
| `solicitud_origen` | Uno de los dos valores de origen. |
| `solicitud_area` | Área / persona contiene el texto. |

Vacío significa todos. Un origen o responsable inválido responde HTTP 400 sin escrituras. Los paginadores conservan estos parámetros. El contexto `seguimiento` entrega `busqueda`, `territorio`, `area`, `origen`, `funcionario`, `funcionarios` y `origenes` a los roles locales; los controles de la mesa los envían por GET al servidor, no filtran solo la página visible. Las opciones de responsables proceden del listado autorizado antes de los filtros operativos, nunca de otra delegación. `realizadas` cuenta todas las solicitudes realizadas del alcance y cargo antes de los filtros operativos, no solo la página; no cambia la exigencia de evidencia aprobada.

Los roles globales siguen recibiendo solo agregados: no reciben filas, responsables ni nuevos valores de texto. Los filtros privados no vacíos responden HTTP 400 para impedir sondeos de identidad mediante cantidades. El detalle, fotos, avances e historial mantienen sus permisos anteriores.

## Retirar una actividad del listado

En **Realizadas y aprobadas** y **Mis actividades**, para las filas que aún están en el Tubo, el Funcionario responsable activo puede usar **Retirar del Tubo** solo en sus propias actividades. Ver las actividades de compañeros no permite retirarlas. La acción requiere POST autenticado y protección CSRF; no existe para solicitudes futuras.

El retiro solo oculta la actividad del listado: conserva **Mis actividades**, foto protegida, revisión, historial y puntaje. Puede retirarse incluso con evidencia aprobada o período cerrado, porque no es una edición de evidencia. No devuelve cupo diario. El historial registra al responsable que realizó el cambio; repetir el retiro no agrega otro cambio.

## Enviar y verificar un resultado

1. El funcionario responsable activo abre su solicitud y usa **Enviar foto para verificar** (JPG, PNG o WEBP, hasta 5 MB).
2. La solicitud queda **Por verificar**. Todavía no suma a las metas. No admite cambios de avance, reasignación ni otra foto mientras espera revisión.
3. El delegado activo de la misma delegación abre **Ver foto protegida** y guarda su decisión.
   - **Rechazar** exige motivo, lo deja en el historial y devuelve la solicitud a **En proceso**. Si falta el motivo, el error aparece junto al campo en la misma vista; se conserva la decisión seleccionada y no cambia la solicitud. El responsable puede enviar otra foto.
   - **Aprobar** requiere que hoy pertenezca a un período abierto y que el responsable y el ítem sigan siendo compatibles. Crea una única actividad con fecha de aprobación, evidencia aprobada y validación canónica. Desde entonces queda **Realizado** y suma a las metas existentes.

Las fotos se entregan por una ruta autenticada, nunca por enlaces MEDIA. El historial conserva los rechazos y la aprobación. Las decisiones o entregas con una revisión obsoleta muestran «La solicitud cambió. Recargue antes de reintentar.» y no cambian la solicitud ni sus contadores. Recargue antes de reintentar; no se puede aprobar dos veces.

Las actividades y evidencias anteriores conservan sus rutas y reglas. Este flujo no convierte la fecha límite en fecha de cumplimiento ni cuenta solicitudes antes de aprobarlas.

## Verificación de la primera entrega

La suite aislada pasó 630 pruebas y la verificación independiente aprobó los controles de concurrencia y autorización. En Ego Lite, una actividad guardada sin Tubo no apareció en el listado; otra guardada con Tubo apareció y pudo retirarse sin desaparecer de Mis actividades. Después de siete cargas, el octavo ingreso mostró el error de cupo y no creó otra actividad. La prueba usó una base efímera en memoria; el retiro no liberó cupo. No se obtuvieron capturas por ventana minimizada ni se afirma una auditoría visual nueva.

### Verificación funcional anterior

La suite de la entrega anterior pasó 612 pruebas. La verificación independiente auditó ocho comprobaciones de alcance, privacidad y revisión, con resultados vinculados al código por SHA-256. Ego Lite comprobó ingreso sin foto, entrega posterior, rechazo contextual, cargo propio/todos y contactos sin acceso al historial privado de compañeros. Formulario y Tubo se revisaron en claro y oscuro a 320, 390, 768 y 1280 px, sin desbordamiento horizontal de página. Las pruebas que escriben usaron datos aislados; la activación conservó los datos y accesos de la base poblada. No se migraron bases de uso ni se publicaron cambios. No se afirma una auditoría completa de accesibilidad ni de zoom de texto.

## Evidencia T2 (S1–S4)

Las pruebas HTTP aisladas cubren envío, protección de archivos, rechazo y reenvío, revisión obsoleta, bloqueo de avance/reasignación y período cerrado. Consultan también actividades, historial de validaciones y metas por cargo: el avance pasa de 0/2 a 1/2 solo al aprobar, sin duplicarse al reintentar. No se aplican migraciones a bases reales o demo.

## Consultar el Tubo y los plazos

El Funcionario usa **Registrar actividad** desde todos sus accesos: una fecha posterior a hoy crea una solicitud con esa fecha límite. La foto es opcional; si se adjunta, queda **Por verificar**, sin sumar a las metas. La URL antigua redirige en GET y conserva los datos del POST bajo las mismas validaciones. Consulte [el ingreso único](ingreso-funcionario.md).

El Delegado conserva **Ingresar solicitud futura** desde **Asignar actividad** y El Tubo, con su selección de responsable y flujo de asignación sin cambios.

En **El Tubo**, las pestañas GET descritas arriba reemplazan las antiguas **Seguimiento** y **Actividades registradas**. Sin JavaScript se navega por los mismos enlaces y solo se muestra la sección activa. Las solicitudes se ordenan por fecha límite ascendente y se paginan de 20 en 20. Funcionario y Delegado ven el listado de su delegación: descripción, código, responsable, cargo del ítem, estado y contacto (persona, teléfono y junta cuando existen). El Funcionario abre solo sus propios detalles y fotos; ver a un compañero en la lista no permite abrir su detalle, historial o foto, ni cambiar, reasignar, subir o validar evidencia. El Delegado conserva sus rutas autorizadas de gestión. Coordinador y administrador reciben exclusivamente cantidades por estado y plazo, sin enlaces de detalle ni datos personales.

El estado operativo tiene su propia etiqueta de color tanto en la tabla como en la ficha: **Ingresado** neutro, **Pendiente** y **Por verificar** ámbar, **En proceso** azul costero y **Realizado** verde. El texto siempre acompaña al color. El plazo conserva una etiqueta independiente: una solicitud **Por verificar** puede seguir vencida; el color de realización no reemplaza la aprobación de evidencia.

- **Vencida**: fecha límite anterior a hoy.
- **Por vencer**: desde hoy hasta el último día de anticipación configurado inclusive (inicialmente siete días).
- **En plazo**: después de la anticipación configurada.
- **Realizado**: sin alerta, aunque la fecha límite haya pasado.

Las cantidades describen plazos operativos aunque se desactive una regla; «Aviso desactivado» suprime el mensaje y la decoración de alerta, no cambia filtros, estado ni fecha. La prioridad de una regla activa determina la severidad visual. Los avisos muestran cantidades del alcance autorizado y cargo seleccionado, antes de aplicar estado o urgencia. El detalle también muestra el plazo con texto, no solo color. **Por verificar** conserva las alertas mientras espera decisión. Ninguna solicitud suma a las metas antes de aprobar la foto.

Cuatro tarjetas muestran **En seguimiento** (total con todos los filtros de solicitudes), **Vencidas**, **Por vencer** y **Realizadas** (cargo y alcance autorizados antes de todos los filtros de solicitudes, incluidos búsqueda, responsable y campos municipales). No representan totales de la página. Realizadas exige evidencia aprobada, nunca evidencia pendiente.

La barra GET muestra únicamente los filtros de la sección activa. Tubo agrupa búsqueda, estado, plazo y responsable bajo **Seguimiento de solicitudes**; el desplegable municipal reúne territorio, origen, área y cargo. Realizadas y aprobadas y Mis actividades usan **Filtros históricos**, con período, código, ítem, evidencia y funcionario. Aplicar reinicia la página activa; los paginadores conservan los filtros y la sección. Ambas tablas conservan desplazamiento horizontal interno en pantallas estrechas. El seguimiento mantiene sus seis columnas y ancho mínimo de 890 px, como la referencia; no transforma las filas en tarjetas. La fecha de una actividad histórica se etiqueta **Fecha registrada**: no es un plazo ni genera alertas de vencimiento.

### Detalle privado y accesos específicos

El resumen conserva **Gestionar solicitud** / **Abrir mi solicitud** para abrir la ficha completa. Su segunda acción ya no repite ese destino: **Registrar avance** abre `#actualizar-avance` solo para dueño o Delegado activo cuando el estado permite editar (distinto de **Por verificar** y **Realizado**); en otro caso **Consultar historial** abre `#historial-seguimiento`. No son páginas nuevas ni permisos nuevos. **Revisar evidencia** conserva `#revision-evidencia` y sus condiciones anteriores. Los compañeros no reciben enlaces privados.

La ficha agrupa contacto y territorio, compromiso municipal y dependencia en una cuadrícula de datos; el área de trabajo lateral mantiene los formularios autorizados y el estado real de aprobación. El historial tiene sección propia, siempre disponible. En móvil las columnas se apilan; el índice nativo permite saltar al avance o al historial sin JavaScript. Los temas usan los tokens compartidos y CSS exclusivo del detalle. Los mensajes de Django se muestran una sola vez desde la plantilla base; los errores de operación y validación permanecen visibles con sus contratos HTTP 400/409 anteriores.

Dirección visual: `design/detalle-solicitud/01-ficha-operativa.html`, manifiesto `design/detalle-solicitud/design.json`. La maqueta usa datos ficticios, fuentes del sistema y los colores aprobados de `tema.css` / `design.md`, no la paleta histórica del inventario. La verificación HTTP aislada no sustituye la comprobación visual de ambos temas, teclado, zoom y tamaños móviles por el orquestador.

Verificación del rediseño del detalle: 676 pruebas de la suite completa, 40 pruebas focalizadas y tres comprobaciones independientes en bases aisladas preservaron la matriz de roles/estados, CSRF, multipart, revisiones y respuestas 400/409 sin cambios de datos. Ego Lite recorrió los enlaces reales desde el resumen al formulario de avance, historial de solo lectura y revisión del Delegado; las anclas alcanzaron sus secciones. Se inspeccionaron capturas a 1440 px y a 390 px en claro/oscuro, sin desbordamiento de página. Evidencia local en `design/detalle-solicitud/review-funcionario-1440.png`, `review-delegado-1440.png`, `review-mobile-light.png` y `review-mobile-dark.png`. No se modificó la base poblada ni se ejecutaron escrituras desde el navegador de prueba. No constituye una auditoría completa de accesibilidad o zoom.

### Mesa de trabajo y resumen

Con JavaScript, la descripción completa es el botón de selección, con nombre accesible **Ver ficha de código: descripción** y sin título visual duplicado. Actualiza el **Resumen de seguimiento** lateral por encima de 1150 px. Hasta 1150 px, el mismo panel queda apilado debajo del listado, sin reparentado por JavaScript. Sus campos usan cuatro columnas y, hasta 650 px, una. La tabla mantiene su desplazamiento horizontal interno. El cambio de ancho solo modifica la cuadrícula CSS; no duplica identificadores, no fuerza desplazamiento ni mueve el foco, y no consulta el servidor. La selección se indica también mediante `aria-pressed`, sin desplazar el foco. La tabla conserva las seis columnas de la referencia: número/ingreso, descripción/código, solicitante/territorio/origen, responsable/área/cargo, compromiso/plazo y estado/evidencia. El ingreso usa la fecha real de creación, no una fecha histórica inventada. La ficha incorpora campos municipales opcionales con **Sin informar** al faltar datos. Solo el dueño o Delegado recibe dependencia, último movimiento real fechado y enlaces de foto protegida; ni las plantillas ocultas de compañeros incluyen esos datos. Dos subconsultas dentro de la consulta paginada evitan N+1; el historial completo sigue en el detalle canónico. La trazabilidad muestra la creación real y, únicamente al dueño o Delegado, el último movimiento real con su fecha; no inventa eventos ni actores. Sin movimientos solo muestra el ingreso. La leyenda inferior explica Vencida, Por vencer (hasta la anticipación configurada) y Realizado (Trabajo ejecutado). Los textos breves de las métricas conservan el alcance de los contadores mediante descripciones accesibles, sin alterar sus cantidades.

El Delegado usa **Gestionar solicitud** para abrir el detalle canónico autorizado; el Funcionario usa **Abrir mi solicitud** en las propias y ve **Solo consulta del equipo** en las de compañeros. Sin JavaScript se conservan los enlaces **Abrir …** de la tabla para propietarios y delegados. No hay nuevas escrituras ni consultas de detalles por JavaScript. Coordinador y administrador mantienen únicamente agregados, sin fichas ni botones de selección. El Delegado activo ve **Revisar evidencia** únicamente con solicitud **Por verificar** y foto; el enlace abre `#revision-evidencia` en el detalle canónico, nunca aprueba por GET. En el histórico solo aparece para evidencia pendiente, no aprobada ni rechazada. El Funcionario conserva el flujo canónico de avances y foto, sin acción de revisión. No se agregaron datos de ejemplo ni cambios de permisos.

Verificación de la composición municipal: **668 pruebas** aprobadas, migraciones sin deriva y comprobación independiente de permisos/contratos sin bloqueos reproducidos. En Ego Lite se comparó el HTML de referencia con ambos roles a 1440 px: cuatro tarjetas, seis columnas, cuadrícula de tabla/ficha `1021px 340px` y distribución de filtros `522.797px 261.398px 261.398px 261.398px`, iguales a la referencia en ese viewport. La búsqueda por servidor devolvió una fila al filtrar «Taller» y las pestañas mostraron el histórico real. El Delegado recibió la revisión canónica de una solicitud por verificar con foto; el Funcionario no recibió revisión ni enlaces/notas privadas de compañeros, y seleccionó su propia ficha con Enter conservando foco. A 390 px se inspeccionaron capturas claro/oscuro: seis columnas con desplazamiento interno, ficha apilada y un solo panel, sin desbordamiento de página. Sin JavaScript ambos listados y el enlace canónico de revisión permanecieron disponibles. Capturas locales: `design/tubo-municipal/municipal-reference-1440.png`, `municipal-delegado-1440.png`, `municipal-funcionario-1440.png`, `municipal-mobile-390.png`, `municipal-mobile-dark-390.png` y `municipal-layout-1440.png`. Se conserva la navegación real de cada rol y se muestran datos reales, no las filas ni acciones simuladas de la maqueta. No se afirma igualdad píxel a píxel del contenido, todos los tamaños ni una auditoría completa de accesibilidad. Las pruebas mutantes usaron bases aisladas; la copia local se respaldó antes de migrar y la base original no se modificó.

Evidencia visual anterior (no certifica la nueva composición de seis columnas): las pruebas HTTP de `agenda.test_tubo_delegacion` y `agenda.test_seguimiento` pasaron 15 comprobaciones focalizadas tras el ajuste. Ego Lite comprobó esta composición con datos ficticios en una base de pruebas en memoria: a 1440 px, el Delegado mostró las tres tarjetas, filtros alineados y ficha lateral; a 390 px, el Funcionario seleccionó su solicitud con Enter, conservó el foco y recibió una única ficha inmediatamente después de la fila, sin enlace privado a solicitudes de compañeros ni desbordamiento de página. Las capturas móviles claro/oscuro se inspeccionaron; al volver a escritorio, la ficha regresó al lateral sin duplicarse. Evidencia en `design/tubo-municipal/refined-desktop.png`, `refined-mobile.png` y `refined-mobile-dark.png`. Esta comprobación no ejecutó escrituras ni certifica una auditoría completa de accesibilidad o todos los tamaños intermedios.

El parámetro compartido `cargo` filtra ambos listados por el **cargo del ítem**, no por el cargo actual de la persona. Sin parámetro, el Funcionario inicia en su cargo; `cargo=` selecciona **Todos los cargos** de su delegación. El Delegado inicia en todos los cargos de su delegación; los roles globales mantienen sus agregados. Se admiten catálogos históricos inactivos. Un identificador malformado o ajeno al catálogo de ítems autorizado y al cargo propio asignado responde HTTP 400 sin modificar datos ni contadores. Las opciones de ítem, evidencia y funcionario parten del listado autorizado, período y cargo actuales; no incluyen otra delegación. El selector de cargo usa el catálogo de ítems de la delegación, incluso si un cargo no tiene filas en el período, e incluye el cargo propio asignado del Funcionario aunque aún no tenga ítems. En ese caso el filtro inicial muestra un listado vacío, no un error; **Todos los cargos** permite consultar los demás cargos autorizados.

Los filtros operativos usan `solicitud_estado` (`ingresado`, `pendiente`, `en_proceso`, `por_verificar`, `realizado`) y `solicitud_urgencia` (`vencida`, `por_vencer`, `en_plazo`, `realizado`). Vacío significa todos. `solicitud_pagina` exige un entero positivo; una página superior al total muestra la última. Valores inválidos responden HTTP 400. Estos parámetros no reutilizan `estado`, `item`, `funcionario`, `codigo` ni `pagina` del listado histórico. El paginador conserva el período y los demás parámetros; aplicar el formulario reinicia ambas páginas.

La frontera de listado vive en `agenda/lectura_tubo.py`; no se usa para detalles, archivos ni escrituras. Los selectores canónicos de perfil, metas y permisos de entrega conservan su alcance anterior. Las pruebas HTTP de `agenda.test_tubo_delegacion` comprueban contactos visibles, cargo inicial/todos, aislamiento de otra delegación, rutas privadas denegadas con imágenes PNG reales, agregados globales, un formulario y consultas constantes al añadir filas. La composición usa tokens compartidos; la comprobación visual de ambos temas y tamaños quedó registrada en la verificación funcional.

La fecha límite y los avisos son independientes del período seleccionado, incluso sin período abierto. El período sigue limitando solo las actividades registradas y las metas. Las pruebas HTTP de `agenda.test_seguimiento` cubren límites de fechas, roles, filtros inválidos, orden, paginación, enlaces y conservación de consultas históricas. La suite completa y la comprobación visual en navegador también finalizaron; sus límites se indican en la verificación funcional. Esa evidencia corresponde a la entrega anterior en main. La primera entrega de cupo y retiro se trabaja en `docs/requerimientos-octubre-2026`, sin publicación ni merge.
