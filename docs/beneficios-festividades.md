# Registro de beneficios para infancias

Módulo `beneficios`: registra inscripciones de menores a los regalos de una festividad, controla que el mismo RUT no se inscriba dos veces entre delegaciones, asigna el trabajo al Funcionario, registra la entrega y confirma el puntaje del Delegado.

Las reglas de negocio, requisitos y casos de prueba que este documento resume están en [requerimientos de beneficios y festividades](requerimientos-beneficios-festividades.md); ese documento manda ante cualquier duda. Este describe **lo implementado**.

## Qué hace

Reemplaza el formulario externo y la planilla: la inscripción queda en el sistema con su estado, su responsable y su constancia, y el proceso es independiente del cupo diario y del cierre semanal (RN-19). Es un proceso separado porque inscribir y entregar un regalo no es una actividad de gestión: solo comparte el catálogo de ítems cuando el Delegado confirma el punto.

Las pantallas viven en `beneficios/urls.py` y la entrada **Beneficios** aparece en los cuatro menús por rol. Un despliegue que quite `beneficios` de `INSTALLED_APPS` o de `config/urls.py` rompe esa navegación.

| Pantalla | Nombre de ruta | Qué hace |
| --- | --- | --- |
| Listado | `beneficios:inscripcion_listado` | Inscripciones del alcance del actor, con filtros combinables, búsqueda por RUT o nombre y RUT enmascarado |
| Alta | `beneficios:inscripcion_crear` | Inscripción de un menor en una festividad dentro de su ventana |
| Detalle | `beneficios:inscripcion_detalle` | Datos del registro, RUT según visibilidad, acciones disponibles |
| Asignar | `beneficios:inscripcion_asignar` | Delegado asigna a un Funcionario de su delegación |
| Validar · Entregar · Anular | `beneficios:inscripcion_validar`, `…_entregar`, `…_anular` | Cambios de estado auditados |
| Confirmar puntaje | `beneficios:inscripcion_confirmar_puntaje` | Delegado elige el ítem y deriva la actividad |
| Reporte | `beneficios:reporte` | Agregados de una festividad, sin datos personales |

## Pantalla de inscripciones

El listado sigue la referencia visual actualizada conservando el fondo, el sidebar y el logo del sistema: usa `--bg`, `--surface`, `--line`, `--accent`, `--nav`, `--nav-2`, `--soft` y `--accent-fg` de `agenda/tema.css` y respeta ambos temas. Los degradados y los bordes translúcidos de la cabecera y del panel de detalle se componen con esos tokens (`linear-gradient` y `color-mix`), sin declarar una paleta propia ni redefinir `--bg`. La maqueta vive en `templates/beneficios/inscripcion_listado.html`, `beneficios/static/beneficios/beneficios.css` y, para el panel, `beneficios/static/beneficios/panel.js`. El estilo de la pantalla está bajo `.beneficios-pantalla` y el del contenido del detalle —compartido con la página— bajo `.beneficios-detalle`: el alta y el reporte conservan su maqueta y sus tablas.

- **Cabecera compacta.** Una pastilla de contexto (Beneficios / delegación / festividad), el título «Inscripciones y Entrega por Festividad» y las acciones de alta y reporte sobre el degradado del sistema, en menos de una franja de 130 px. La explicación de privacidad ya no ocupa un párrafo en la cabecera: queda como nota breve del listado, junto al título de la tabla.
- **Cuatro tarjetas de cifras.** Festividad activa con su ventana de inscripción, inscripciones totales con las altas de hoy, entregadas y validadas con el porcentaje de avance, y anuladas. Todo sale de una consulta agregada sobre el mismo queryset ya acotado al rol y a los filtros del listado. Si no hay filtro de festividad y hay varias en ventana, la tarjeta declara ese estado y aclara que las cifras suman todas las festividades del alcance; si no hay ninguna, lo dice. Sin inscripciones no se muestra porcentaje.
- **Pestañas y alcance.** Dos pestañas compactas —listado y formulario de alta cuando el rol puede crear— y el alcance de los datos a la derecha. El reporte se ofrece solo en la cabecera, según `puede_ver_reporte`, para no repetir la navegación.
- **Búsqueda y filtros.** Una tarjeta con la búsqueda por RUT normalizado o nombre y los cuatro selectores (festividad, delegación, estado y rango de edad) en una sola fila de escritorio, con la ayuda del RUT bajo el campo, el contador de resultados, `Filtrar` y `Limpiar filtros` solo cuando hay filtros reconocidos.
- **Listado de siete columnas.** Código, menor con su organización, RUT enmascarado, festividad con su delegación, rango, estado como píldora con color y texto, y el enlace `Ver detalle`. El código y el RUT no se parten; si la tabla no cabe, el desplazamiento queda confinado a `.tw`.
- **Sin selección automática.** Ninguna fila se resalta al cargar y ninguna ficha se precarga: el listado abre a todo el ancho y la persona elige la fila que quiere ver. El HTML inicial no incluye el RUT completo, el folio RSH ni el contenido del detalle, tampoco en atributos `data-`.
- **Estados vacíos.** Sin registros se explica que todavía no hay inscripciones; con filtros sin coincidencias se explica que ningún registro coincide y los filtros siguen en el formulario. El panel sigue cerrado en ambos casos.

En pantalla media las tarjetas y el panel se apilan: el detalle pasa bajo el listado y ocupa todo el ancho. En pantalla angosta los controles conservan su tamaño de toque y el desplazamiento horizontal de la tabla queda confinado a `.tw`, sin desbordar el documento.

## Panel de detalle en el listado

El detalle de una inscripción se abre en un panel lateral **dentro del listado**, sin cambiar de página. El panel está cerrado al cargar y ocupa aproximadamente el 45% del ancho cuando se abre; en pantalla angosta se apila bajo la tabla con el ancho completo.

- **Abrir.** El clic normal en `Ver detalle` de una fila pide la ficha autorizada y la muestra al lado del listado. El panel lleva el foco y se desplaza a la vista; la fila elegida queda marcada. La URL, los filtros, la página y el scroll del listado no cambian.
- **Cerrar.** `Volver al listado` dentro del panel y la tecla `Escape` cierran el panel, devuelven el foco al enlace de la fila y restauran el scroll del listado. Al cerrar, el contenido del detalle se elimina del documento de inmediato.
- **Cambiar de fila.** Elegir otra fila descarta el contenido anterior antes de la nueva respuesta, cancela la petición anterior y descarta cualquier respuesta que llegue tarde. Nunca se muestran dos fichas ni datos de la fila anterior.
- **Contenido.** Cabecera degradada con el código, la festividad y la delegación («Volver al listado» incluido); tarjeta de la persona beneficiaria con nombre, RUT según visibilidad escalonada, rango de edad, género, folio y tramo RSH, agrupación, teléfono y correo; tarjeta de festividad y entrega con los cuatro hitos reales del proceso —Inscrita, Validada, Entregada y Puntaje OK— con su fecha y su responsable, o el aviso explícito cuando la inscripción está anulada; y la tabla de auditoría con fecha, responsable y cambio. No se inventa un estado verificado de RSH: el sistema no registra ese dato. El botón «Volver al listado» vive sobre el degradado de la cabecera: su texto, borde, hover y foco se resuelven con los tokens del tema (`--accent-fg` y `color-mix`) para conservar el contraste en los temas claro y oscuro, sin tocar el fondo del documento ni la navegación.
- **Acciones.** El panel reutiliza los mismos formularios del detalle: asignar o cambiar la asignación, validar, registrar la entrega, anular y confirmar el puntaje, con sus campos, sus errores, su CSRF y sus permisos. Los POST del panel se envían a las rutas de siempre y el resultado —éxito o error de validación— se muestra dentro del panel. Mientras un POST está en vuelo no se puede cerrar el panel, cambiar de fila ni reenviar el formulario. Si el resultado no se puede confirmar, el panel no repite la escritura: ofrece releer el estado guardado con un GET seguro. Un estado inesperado tampoco se interpreta como prueba de nada: con la redirección seguida el 403 puede venir del GET posterior a una escritura ya guardada y un formulario con errores también llega con 200, así que el aviso del panel declara el resultado incierto y nunca afirma «no se guardó nada». La única confirmación de un guardado es el contenido o el aviso que devuelve el servidor.
- **Lista al día.** Después de una acción confirmada, el panel relee el listado y las cifras con la URL actual —filtros y página incluidos— sin recargar la pantalla; la fila elegida sigue marcada si permanece en el listado. Si esa relectura falla, el panel lo dice de forma neutra: la lista puede mostrar datos anteriores y hay que recargarla; no se afirma un éxito ni una reversión que no consten, y los errores de validación que el servidor devolvió siguen visibles en el panel.
- **Respuestas que llegan tarde.** Cerrar o elegir otra fila invalida toda respuesta pendiente: la relectura del listado comprueba la ficha vigente antes de pedirla, después de cada espera y antes de reemplazar el listado, las cifras o el aviso. Ni un éxito ni un fallo de una relectura obsoleta tocan la ficha nueva, el listado ni el aviso de la selección vigente.

La página de detalle y el panel comparten el mismo contenido (`templates/beneficios/_detalle_contenido.html`) y la misma vista autorizada: `beneficios:inscripcion_detalle`. Con la cabecera `X-Beneficios-Panel: 1` la vista responde solo ese contenido, con los avisos flash incluidos una vez y `Cache-Control: private, no-store`; sin la cabecera responde la página completa de siempre, también sin caché. La cabecera no concede permisos: el rol, la delegación, la visibilidad del RUT y la protección CSRF se resuelven en la misma vista y las mismas rutas POST que ya existían, y por eso el panel no tiene endpoint propio.

**Sin JavaScript** nada de esto se interpone: cada fila conserva su enlace `Ver detalle` con la URL del detalle y los formularios siguen enviándose y redirigiendo como antes. El panel no se muestra, no reserva espacio y no queda un hueco vacío.

### Regresión funcional en navegador

`scripts/test_beneficios_panel.mjs` comprueba el comportamiento real del panel sobre el DOM público y las respuestas de red: abrir, cerrar y `Escape`, URL intacta, foco devuelto y contenido sensible borrado; formulario inválido con relectura del listado fallida; POST real una sola vez con una redirección que termina en 403 y relectura confirmada por un GET público independiente; relecturas obsoletas (éxito y fallo) al cambiar de fila y al cerrar; y POST en vuelo que bloquea cerrar, cambiar de fila y reenviar. No llama funciones internas del panel ni usa un framework de DOM: instrumenta `fetch` con los globales del runtime de navegador del revisor (`taskSpace`) y `node:assert`, restaura `fetch` al terminar y no reprocha el POST automáticamente.

Se ejecuta solo contra un servidor de demo aislado con base desechable recién sembrada, nunca contra la base real:

```js
// En el runtime de navegador, con una tarea ya autenticada como Delegado
// en el listado, antes de importar el módulo:
globalThis.BENEFICIOS_PANEL_TEST = {
  spaceId: 35, pageLabel: 'p1', disposable: true,
  baseUrl: 'http://127.0.0.1:8011/beneficios/inscripciones/',
  recordUrl: 'http://127.0.0.1:8011/beneficios/inscripciones/1/',
  otherRecordUrl: 'http://127.0.0.1:8011/beneficios/inscripciones/4/',
};
// Reemplazar C:/ruta/SGR por la ruta absoluta del repositorio.
await import('file:///C:/ruta/SGR/scripts/test_beneficios_panel.mjs');
```

Las tres URL deben compartir el origen y apuntar a `localhost`, `127.0.0.1` o `[::1]`, y `disposable` debe ser `true`; el guion se niega a correr sin esas guardas. El fixture debe traer los dos registros «Inscrita», sin asignación y con formulario de asignación, y el principal sin entrega: el guion lo verifica con un GET público antes de escribir y falla con un mensaje claro si la base ya se usó. Solo muta ese fixture desechable (validar y asignar desde el panel), así que cada ejecución exige volver a sembrarlo; si algo falla no se crea otro espacio para «recuperar». No se define un runner nuevo ni se ejecuta en la suite de Django: la sintaxis del módulo se comprueba con `node --check`, que no reemplaza esta prueba funcional.

Lo que la regresión no cubre se revisa a mano: con JavaScript desactivado, el panel no aparece y cada enlace abre la ficha completa; en 390 px el panel se apila bajo el listado sin desbordar el documento; los dos temas se revisan con la captura de la ficha abierta.

El sidebar, el logo y la barra superior conservan su implementación anterior al rediseño de Beneficios. No se carga una hoja de estilos adicional para la navegación ni se cambia la identidad de la cuenta. Se mantienen el período, el tema, las alertas, el perfil, la salida por POST con CSRF y el menú móvil originales. La búsqueda funcional de beneficios permanece en los filtros del listado; el buscador visual de la barra superior no incorpora una funcionalidad nueva.

## Entidades

| Entidad | Contenido | Notas |
| --- | --- | --- |
| `Festividad` | Nombre, año, fecha del evento, apertura y cierre de inscripción, cupo opcional, activa | Nombre único por año. La fecha del evento puede quedar después del cierre |
| `CupoDelegacion` | Festividad, delegación y límite | Convive con el cupo global; no consume cupo diario |
| `RangoEdad` | Nombre, `valor` (edad mínima) y activo | Catálogo cerrado, sin texto libre |
| `TramoRSH` | Nombre, `valor` (porcentaje) y activo | Catálogo cerrado, sin texto libre |
| `Inscripcion` | Festividad, delegación, persona, rango de edad, género, folio RSH, tramo RSH, agrupación, teléfono, correo, código, actor y fecha de alta, Funcionario asignado, quién asignó y cuándo, estado, entrega, actividad derivada, confirmación del punto | No guarda RUT propio: el RUT vive en `organizacion.Persona` |
| `IntentoDuplicado` | Festividad, delegación del intento, RUT enmascarado, actor y fecha | Constancia del alta rechazada; no crea inscripción ni persona |

Reutiliza, sin duplicarlas: `organizacion.Delegacion` (solo delegaciones activas, RN-13), `organizacion.OrganizacionComunitaria` (la agrupación o JJ.VV.), `organizacion.Persona` (el menor, con RUT normalizado y único, RN-24), `actividades.Actividad` (la actividad derivada del punto confirmado) y `organizacion.RegistroAuditoria` (los cambios de estado).

## Reglas principales

- **Duplicado (RN-01, RN-15).** Un RUT no se inscribe dos veces en la misma festividad, aunque lo intente otra delegación: la unicidad `(festividad, persona)` está en la base y responde «RUT ya ingresado» sin revelar dónde está el registro. El intento rechazado deja un `IntentoDuplicado` con el RUT enmascarado. El mismo RUT sí puede inscribirse en otra festividad.
- **Ventana (RN-08).** La ventana y la festividad activa condicionan solo la creación. Asignar, validar y entregar ocurren cerca o después del evento y no se bloquean por el cierre.
- **Cupo (RN-11).** Puede fijarse por festividad, por delegación o en ambos niveles; se bloquea el que se agote primero y se informa cuál. El conteo y el bloqueo ocurren en la misma transacción del alta.
- **Catálogos (RN-03, RN-04, RN-05).** Rango de edad, tramo RSH y teléfono se validan contra el catálogo y sus reglas. Al editar solo se revalida lo que la edición cambia (T3c), porque un catálogo puede retirarse después del evento sin invalidar el registro histórico.
- **Estados y entrega (RN-12, RN-23).** `inscrita` → `validada` → `entregada`; `anulada` se alcanza desde `inscrita` o `validada`. `entregada` y `anulada` son finales. La entrega es una marca con fecha y responsable, sin archivos, y todo cambio de estado queda auditado con usuario y fecha/hora. No queda rastro de datos del menor en la auditoría.
- **Puntaje (RN-14, RN-20, RN-22).** Sin confirmación del Delegado no hay aporte. La confirmación deriva una `Actividad` con `origen='beneficio'` a nombre del Funcionario asignado —aunque otro registre la entrega— y el vínculo `actividad_derivada` impide que el mismo beneficio aporte dos veces. La actividad derivada no consume cupo diario y no entra al Tubo.
- **Reportes (REQ-12).** Inscritos, validados, entregados, pendientes y anuladas de una festividad, por delegación, agrupación, rango de edad y género, más los intentos de duplicado rechazados. Las cifras se calculan con una consulta agregada por desglose y coinciden con el listado; no exponen RUT, folio RSH, teléfono ni nombre del menor.

## Permisos por rol

| Rol | Alcance | Operaciones |
| --- | --- | --- |
| Funcionario | Solo las inscripciones que le asignaron | No crea inscripciones (rechazo también por URL directa). Valida y registra la entrega de las suyas; consulta solo las propias |
| Delegado | Su delegación | Crea, asigna a un Funcionario de su delegación, valida, entrega, anula y confirma el punto. Ve su reporte y no el de otra delegación |
| Coordinador | Todo el proceso | Crea y consulta; ve el reporte global y puede acotarlo a una delegación |
| Administrador | Todo el proceso | Lo mismo que Coordinación; ve además los intentos de duplicado rechazados, desglosados por delegación |

El RUT completo solo lo ven Administración, el Delegado de la delegación del registro y quien lo inscribió; los demás ven el RUT enmascarado. El listado muestra siempre el RUT enmascarado y no expone el folio RSH. El reporte no expone datos personales a ningún rol.

## Retención de datos

El folio RSH, el teléfono y el correo se conservan **doce meses** después del cierre de inscripción de la festividad. Cumplido el plazo se eliminan y quedan los agregados.

| Aspecto | Comportamiento |
| --- | --- |
| Plazo | `BENEFICIOS_RETENCION_MESES` en `config/settings.py`, configurable por esa variable de entorno. Por defecto `12`. Se lee en un solo lugar: `beneficios.retencion.plazo_meses` |
| Criterio de vencimiento | `cierre_inscripcion + plazo` en meses calendario, calculado con la fecha local (`timezone.localdate`), no con la del evento. Cumplida esa fecha los datos se eliminan; el día anterior todavía están disponibles |
| Qué se elimina | Folio RSH, teléfono y correo de la inscripción: quedan vacíos |
| Qué se conserva | Festividad, delegación, estado, rango de edad, tramo RSH, género, agrupación, código, actor y fecha del alta, asignación, entrega, actividad derivada y confirmación del punto. Por eso los agregados del reporte se siguen calculando igual |
| Vínculo del menor | La inscripción deja de apuntar a la persona original y apunta a una persona anonimizada, **marcada como preservada y sin RUT**. Es propia de cada registro, porque la unicidad `(festividad, persona)` impediría compartir una sola entre varias inscripciones de la misma festividad |
| Maestro de personas | No se modifica. El RUT vive en `organizacion.Persona`, compartido con las organizaciones: la persona original conserva nombre, RUT y contactos. La limpieza no lo borra (L50) |
| Idempotencia | Un registro ya vinculado a una persona preservada sin RUT no se vuelve a limpiar ni se cuenta otra vez: esa marca es la constancia de la limpieza |

**No hay excepción por reclamo** (decisión del equipo, L46). Todo registro vencido se limpia, aunque exista un reclamo abierto. Consecuencia asumida: un reclamo posterior al plazo queda sin respaldo en el sistema; la atención debe resolverse con la constancia que la persona usuaria conserve. Si el municipio necesita cubrir reclamos formales de largo plazo, se cambia el plazo en configuración —no en código— y se documenta la decisión.

La limpieza **no** crea, edita ni borra datos de `organizacion`: solo agrega la persona anonimizada y deja de referenciar a la original. No hay botón en pantalla; es una tarea de operación.

## Comandos disponibles

```bash
python manage.py purgar_beneficios            # limpia y cuenta los registros vencidos
python manage.py purgar_beneficios --dry-run  # solo cuenta, sin modificar nada
```

| Comando | Qué hace | Salida |
| --- | --- | --- |
| `purgar_beneficios` | Limpia los registros cuyo plazo venció. Todo ocurre en una sola transacción | `Registros vencidos limpiados: N.` |
| `purgar_beneficios --dry-run` | Informa cuántos registros se limpiarían, sin escribir | `Registros que se limpiarían: N. No se modificó ningún registro.` |

El conteo es el de los registros que efectivamente se limpian en esa ejecución, así que una segunda ejecución informa `0`. Con `BENEFICIOS_RETENCION_MESES` inválido (cero, negativo o no numérico) el comando se detiene con `CommandError` antes de escribir, porque un plazo en cero borraría los datos apenas se cierra la festividad. Es adecuado programarlo (cron o tarea diaria) sin `--dry-run`; conviene ejecutar `--dry-run` antes de un cambio de plazo.

## Límites conocidos

- **El maestro conserva el RUT.** Por diseño (L50) la limpieza no borra la persona original. Si el municipio exige eliminar también el RUT del maestro, hay que decidirlo con `organizacion`, porque ese registro se comparte con las organizaciones comunitarias.
- **Un registro anonimizado no se vuelve a guardar desde el formulario de edición**: folio, teléfono y correo vacíos ya no cumplen las exigencias del alta (REQ-04). Pasado el plazo el registro se consulta en agregados y en el detalle, no se edita. Es intencional.
- **Cada limpieza agrega una persona anonimizada al maestro** (una por registro), sin nombre real, sin RUT y sin contactos.
- **No hay marca de fecha de la limpieza.** La constancia es la persona preservada sin RUT. Si se necesita historial de cuándo se limpió cada registro, hay que agregar un campo y su migración.
- **Dos ejecuciones simultáneas** pueden crear dos personas anonimizadas para el mismo registro: la última escritura gana y queda una fila anonimizada sin uso. Ejecutar el comando desde una sola tarea programada.
- **`IntentoDuplicado` conserva el RUT enmascarado indefinidamente.** RN-16 no lo alcanza; si el municipio lo pide, es un cambio aparte.
- **Escrituras masivas** (`bulk_create`, `QuerySet.update` fuera de este módulo, `loaddata`) no pasan por `clean()` ni por el control de cupo.
- **Delegación desactivada.** El servicio y el modelo permiten entregar y confirmar, pero la pantalla responde 403 antes de llegar al modelo, porque `organizacion.actor_vigente` exige delegación activa (L32).
- **Datos del menor en pantallas.** El detalle muestra el RUT según la visibilidad escalonada y el folio RSH a quien tiene alcance; las capturas de evidencia del proyecto no deben incluir esos datos.
