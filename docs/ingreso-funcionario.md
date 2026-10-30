# Un solo ingreso para el Funcionario

Esta guía describe el comportamiento implementado. Ya se aplica el [límite de siete registros diarios](cupo-diario.md), incluidas las solicitudes futuras y cargas del delegado para el mismo funcionario. Se aplica el cierre semanal de los [requisitos de octubre de 2026](requerimientos-octubre-2026.md): semanas de lunes a domingo, cargables hasta el lunes siguiente inclusive, incluso si es feriado, según la fecha local de America/Santiago.

Use **Registrar actividad** desde el menú, inicio, Mi cumplimiento, Mis actividades o El Tubo. La fecha elige el destino; no hay un segundo menú para actividades futuras.

## Registrar

| Fecha elegida | Resultado |
|---|---|
| Fecha realizada de una semana aún cargable | Actividad con código automático, dentro de un período abierto. |
| Posterior a hoy | Solicitud en El Tubo con esa fecha límite, aunque quede fuera del período. |
| Semana cerrada desde el martes siguiente o fecha inválida | Error sin crear registros ni guardar fotos. |

El ítem debe estar activo y corresponder al cargo y delegación de la persona autenticada. No se permite elegir otro responsable. Para una solicitud futura, el contacto es obligatorio; la acción y la dependencia se conservan como avance en El Tubo. Junta de vecinos y dependencia externa requieren fecha futura para no perder datos que una actividad realizada no puede almacenar.

Para una actividad realizada, **Guardar actividad** registra sin mostrarla en el Tubo; **Guardar e ingresar al Tubo** registra una sola actividad y la incluye en el listado. Ambos usan el mismo ingreso canónico, sin duplicar solicitudes ni actividades. Con JavaScript y fecha futura se muestra una sola acción: **Ingresar solicitud al Tubo** (`accion_guardado=tubo`). Sin JavaScript, cualquiera de los dos botones conserva el flujo de solicitud en el Tubo.

Los POST antiguos sin botón conservan `ingresa_agenda` para actividades realizadas. Con fecha futura, esa casilla marcada sigue produciendo un error sin guardar datos ni fotos: desmárquela, porque las solicitudes ya ingresan al Tubo. No combine la casilla antigua con los nuevos botones; una acción desconocida también se rechaza.

El lunes 12 de octubre de 2026 se admiten las actividades del 5 al 11, incluidos sábado y domingo. El martes 13 ya no se admiten: la fecha mínima es el lunes 12. No hay prórroga por feriado. El rechazo ocurre antes de reclamar cupo diario o guardar fotos, también en la asignación del delegado y el POST antiguo.

## Formulario guiado en una página

La fecha aparece primero. Una tarjeta anuncia **Actividad realizada** para hoy o antes, o **Solicitud futura** para después de hoy. La comparación usa la fecha local del servidor (`form.hoy`), no el reloj UTC del navegador. Una fecha vacía mantiene una indicación para completarla; no confirma ningún guardado. El mínimo semanal y la validación del servidor siguen vigentes.

Cada etiqueta distingue obligatorio y opcional. Contacto se exige en el navegador solo para fecha futura; el servidor siempre decide la validez. Junta de vecinos, dependencia, territorio, origen y área/persona se muestran y habilitan solo para solicitudes futuras. Alternar la fecha conserva lo escrito en la página, pero no envía esos campos al guardar una actividad realizada. Si abandona la página sin guardar, esos datos no se conservan.

Sin JavaScript todos los grupos permanecen visibles, con sus ayudas de destino, y los dos botones originales funcionan. Un POST rechazado mantiene los valores que el servidor conserva y muestra un resumen con enlaces y errores junto a los campos. Con JavaScript el foco va a ese resumen, nunca salta al cambiar la fecha. La fotografía debe seleccionarse nuevamente después de un rechazo, como exige el control de archivo del navegador.

No se muestran cupos restantes ni puntuaciones estimadas. La regla de siete registros diarios es informativa, no un contador de uso. La foto es opcional, con formatos, límite y revisión explicados junto al control. No cambia el cierre semanal, el consumo de cupo, la revisión ni el cálculo de metas.

## Verificación del registro guiado

Pasaron 27 pruebas focalizadas y 678 de la suite completa, la comprobación de sintaxis JavaScript y la revisión del diff. No se capturó una ejecución RED antes de implementar; las pruebas posteriores no constituyen evidencia retroactiva de test-first.

Ego Lite comprobó en una base de pruebas en memoria los cambios hoy/futuro: destino y botones correctos, contacto requerido solo para futuro, campos municipales excluidos del envío de actividades realizadas y valores conservados al alternar. El guardado futuro abrió el detalle de una solicitud **Ingresado** con territorio y área persistidos; el guardado de hoy apareció en **Mis actividades**. Se inspeccionaron capturas de escritorio y, tras autorización para completar solo móvil, a 390 px en claro/oscuro: una columna y sin desbordamiento de página. Capturas locales en `design/registro-funcionario/review-desktop-futuro.png`, `review-mobile-light.png` y `review-mobile-dark.png`.

La prueba de navegador sin JavaScript se interrumpió por un timeout CDP y no se repitió; no se afirma que haya pasado. Los errores y la preservación de campos sí están cubiertos por las pruebas HTTP. No se hizo una auditoría completa de accesibilidad, zoom o todos los tamaños. El navegador de prueba no modificó la base poblada. Canvas y evaluación nativa no estuvieron disponibles por la configuración de directorio/alcance; no se atribuye aprobación nativa.

## Evidencia y seguimiento

La foto es opcional (JPG, PNG o WEBP, hasta 5 MB). Una actividad sin foto no suma a las metas; con foto queda pendiente de validación. En una solicitud futura, adjuntarla usa el envío existente y deja la solicitud **Por verificar**, sin crear una actividad cumplida ni aprobarla. Sin foto queda **Ingresado**. La revisión del delegado conserva su flujo actual.

Para una actividad propia sin foto, use **Entregar evidencia** en **Mis actividades**, tenga o no asignación del delegado. La primera foto puede enviarse después del cierre semanal: ese plazo corresponde solo al registro original de la actividad. El período de la actividad debe seguir abierto. La foto queda **Pendiente**, no aprobada, y no suma a las metas hasta la validación del delegado.

Solo el Funcionario dueño activo puede entregar; otros funcionarios, delegaciones y roles no pueden hacerlo. La foto se consulta por la ruta protegida existente, solo por su dueño o el delegado de su delegación. No se permite una segunda entrega inicial: una evidencia rechazada se reenvía con **Corregir**. Las entregas de actividades asignadas y sus resultados de conflicto conservan el flujo anterior.

## Compatibilidad

La URL antigua de solicitud futura redirige al ingreso único en GET para Funcionario. En POST procesa el cuerpo sin redirección: `fecha_limite` se adapta a `fecha` cuando esta no viene informada, y conserva contacto, teléfono, junta y dependencia. No evita la validación de fechas ni acepta estados de aprobación o responsables enviados por el cliente. Un dato que no puede conservarse en el destino elegido produce un error visible, no se descarta.

El Delegado conserva su formulario de solicitud, asignación y servicios; sus nuevas cargas consumen el cupo del funcionario destinatario. La aprobación y el cálculo de cumplimiento no cambian. Consulte [el seguimiento del Tubo](tubo-seguimiento.md) para continuar una solicitud.

## Verificación del cierre semanal y tope

La suite corregida pasó 640 pruebas aisladas. Se comprobó lunes inclusivo, martes cerrado, fin de semana, fecha local, entradas del Funcionario y Delegado, y conservación de solicitudes futuras/evidencias. La prueba diferencial preservó la conversión canónica de fechas y errores de validación del servicio de asignación. En Ego Lite, el mínimo fue 26-10-2026 durante la revisión del jueves 29; el domingo 25 quedó bloqueado en el control nativo y en el servidor, sin cambiar las 105 actividades del funcionario. La fecha futura siguió siendo válida. Se conservó la copia poblada y sus claves; no se migraron bases originales. No hubo capturas por ventana minimizada.

## Verificación anterior al cierre semanal

La suite aislada pasó 630 pruebas. La verificación independiente comprobó concurrencia SQLite, permisos y conservación de datos. Ego Lite verificó ambos guardados, retiro sin borrado y rechazo del octavo ingreso sin liberar cupo por retirar; quedaron siete actividades en Mis actividades y el foco en el resumen del error. Se usaron datos efímeros en memoria, no la base del equipo. Las capturas no estuvieron disponibles por ventana minimizada; no se afirma una nueva auditoría visual completa.

### Evidencia anterior al cupo y los botones

La suite de la entrega anterior pasó 612 pruebas. En Ego Lite se comprobó la fecha inicial válida del control nativo, el rechazo de ocho días de antigüedad conservando los campos y enfocando el resumen de errores, el registro sin foto y la primera entrega posterior a siete días. Formulario y Tubo se revisaron en ambos temas a 320, 390, 768 y 1280 px sin desbordamiento de página; Tab conserva foco visible. No se afirma una auditoría completa de lector de pantalla o zoom de texto. La aplicación de revisión conserva la misma base poblada y sus accesos.
