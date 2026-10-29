# Un solo ingreso para el Funcionario

Esta guía describe el comportamiento implementado. Ya se aplica el [cupo de siete cargas diarias](cupo-diario.md), incluidas las solicitudes futuras y cargas del delegado para el mismo funcionario. El cierre semanal de los [requisitos de octubre de 2026](requerimientos-octubre-2026.md) sigue pendiente: la ventana móvil actual no cambió.

Use **Registrar actividad** desde el menú, inicio, Mi cumplimiento, Mis actividades o El Tubo. La fecha elige el destino; no hay un segundo menú para actividades futuras.

## Registrar

| Fecha elegida | Resultado |
|---|---|
| Hoy hasta 7 días atrás, inclusive | Actividad con código automático, dentro de un período abierto. |
| Posterior a hoy | Solicitud en El Tubo con esa fecha límite, aunque quede fuera del período. |
| Anterior a hoy menos 7 días o inválida | Error sin crear registros ni guardar fotos. |

El ítem debe estar activo y corresponder al cargo y delegación de la persona autenticada. No se permite elegir otro responsable. Para una solicitud futura, el contacto es obligatorio; la acción y la dependencia se conservan como avance en El Tubo. Junta de vecinos y dependencia externa requieren fecha futura para no perder datos que una actividad realizada no puede almacenar.

Para una actividad realizada, **Guardar actividad** registra sin mostrarla en el Tubo; **Guardar e ingresar al Tubo** registra una sola actividad y la incluye en el listado. Ambos usan el mismo ingreso canónico, sin duplicar solicitudes ni actividades. Con fecha futura, cualquiera de los botones conserva el flujo de solicitud en el Tubo.

Los POST antiguos sin botón conservan `ingresa_agenda` para actividades realizadas. Con fecha futura, esa casilla marcada sigue produciendo un error sin guardar datos ni fotos: desmárquela, porque las solicitudes ya ingresan al Tubo. No combine la casilla antigua con los nuevos botones; una acción desconocida también se rechaza.

## Evidencia y seguimiento

La foto es opcional (JPG, PNG o WEBP, hasta 5 MB). Una actividad sin foto no suma a las metas; con foto queda pendiente de validación. En una solicitud futura, adjuntarla usa el envío existente y deja la solicitud **Por verificar**, sin crear una actividad cumplida ni aprobarla. Sin foto queda **Ingresado**. La revisión del delegado conserva su flujo actual.

Para una actividad propia sin foto, use **Entregar evidencia** en **Mis actividades**, tenga o no asignación del delegado. La primera foto puede enviarse después de los siete días: ese límite corresponde solo al registro de la actividad. El período de la actividad debe seguir abierto. La foto queda **Pendiente**, no aprobada, y no suma a las metas hasta la validación del delegado.

Solo el Funcionario dueño activo puede entregar; otros funcionarios, delegaciones y roles no pueden hacerlo. La foto se consulta por la ruta protegida existente, solo por su dueño o el delegado de su delegación. No se permite una segunda entrega inicial: una evidencia rechazada se reenvía con **Corregir**. Las entregas de actividades asignadas y sus resultados de conflicto conservan el flujo anterior.

## Compatibilidad

La URL antigua de solicitud futura redirige al ingreso único en GET para Funcionario. En POST procesa el cuerpo sin redirección: `fecha_limite` se adapta a `fecha` cuando esta no viene informada, y conserva contacto, teléfono, junta y dependencia. No evita la validación de fechas ni acepta estados de aprobación o responsables enviados por el cliente. Un dato que no puede conservarse en el destino elegido produce un error visible, no se descarta.

El Delegado conserva su formulario de solicitud, asignación y servicios; sus nuevas cargas consumen el cupo del funcionario destinatario. La aprobación y el cálculo de cumplimiento no cambian. Consulte [el seguimiento del Tubo](tubo-seguimiento.md) para continuar una solicitud.

## Verificación de esta entrega

La suite aislada pasó 630 pruebas. La verificación independiente comprobó concurrencia SQLite, permisos y conservación de datos. Ego Lite verificó ambos guardados, retiro sin borrado y rechazo del octavo ingreso sin liberar cupo por retirar; quedaron siete actividades en Mis actividades y el foco en el resumen del error. Se usaron datos efímeros en memoria, no la base del equipo. Las capturas no estuvieron disponibles por ventana minimizada; no se afirma una nueva auditoría visual completa.

### Evidencia anterior al cupo y los botones

La suite de la entrega anterior pasó 612 pruebas. En Ego Lite se comprobó la fecha inicial válida del control nativo, el rechazo de ocho días de antigüedad conservando los campos y enfocando el resumen de errores, el registro sin foto y la primera entrega posterior a siete días. Formulario y Tubo se revisaron en ambos temas a 320, 390, 768 y 1280 px sin desbordamiento de página; Tab conserva foco visible. No se afirma una auditoría completa de lector de pantalla o zoom de texto. La aplicación de revisión conserva la misma base poblada y sus accesos.
