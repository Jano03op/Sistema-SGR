# Un solo ingreso para el Funcionario

Esta guía describe el comportamiento implementado. Los [requisitos de octubre de 2026](requerimientos-octubre-2026.md) sustituyen la ventana móvil de siete días por reglas de cierre semanal y añaden una cuota diaria; todavía no están implementados.

Use **Registrar actividad** desde el menú, inicio, Mi cumplimiento, Mis actividades o El Tubo. La fecha elige el destino; no hay un segundo menú para actividades futuras.

## Registrar

| Fecha elegida | Resultado |
|---|---|
| Hoy hasta 7 días atrás, inclusive | Actividad con código automático, dentro de un período abierto. |
| Posterior a hoy | Solicitud en El Tubo con esa fecha límite, aunque quede fuera del período. |
| Anterior a hoy menos 7 días o inválida | Error sin crear registros ni guardar fotos. |

El ítem debe estar activo y corresponder al cargo y delegación de la persona autenticada. No se permite elegir otro responsable. Para una solicitud futura, el contacto es obligatorio; la acción y la dependencia se conservan como avance en El Tubo. Junta de vecinos y dependencia externa requieren fecha futura para no perder datos que una actividad realizada no puede almacenar.

La opción **Mostrar la actividad realizada en agenda** se conserva para actividades realizadas. Si elige una fecha futura y marca esa opción, verá un error junto al campo sin guardar registros ni fotos; los demás datos y la casilla permanecen en el formulario. Desmarque la opción para continuar: las fechas futuras ya se ingresan automáticamente en El Tubo.

## Evidencia y seguimiento

La foto es opcional (JPG, PNG o WEBP, hasta 5 MB). Una actividad sin foto no suma a las metas; con foto queda pendiente de validación. En una solicitud futura, adjuntarla usa el envío existente y deja la solicitud **Por verificar**, sin crear una actividad cumplida ni aprobarla. Sin foto queda **Ingresado**. La revisión del delegado conserva su flujo actual.

Para una actividad propia sin foto, use **Entregar evidencia** en **Mis actividades**, tenga o no asignación del delegado. La primera foto puede enviarse después de los siete días: ese límite corresponde solo al registro de la actividad. El período de la actividad debe seguir abierto. La foto queda **Pendiente**, no aprobada, y no suma a las metas hasta la validación del delegado.

Solo el Funcionario dueño activo puede entregar; otros funcionarios, delegaciones y roles no pueden hacerlo. La foto se consulta por la ruta protegida existente, solo por su dueño o el delegado de su delegación. No se permite una segunda entrega inicial: una evidencia rechazada se reenvía con **Corregir**. Las entregas de actividades asignadas y sus resultados de conflicto conservan el flujo anterior.

## Compatibilidad

La URL antigua de solicitud futura redirige al ingreso único en GET para Funcionario. En POST procesa el cuerpo sin redirección: `fecha_limite` se adapta a `fecha` cuando esta no viene informada, y conserva contacto, teléfono, junta y dependencia. No evita la validación de fechas ni acepta estados de aprobación o responsables enviados por el cliente. Un dato que no puede conservarse en el destino elegido produce un error visible, no se descarta.

El Delegado conserva su formulario de solicitud, asignación y servicios. No cambian modelos, conteos ni aprobación. Consulte [el seguimiento del Tubo](tubo-seguimiento.md) para continuar una solicitud.

## Verificación

La suite final pasó 612 pruebas. En Ego Lite se comprobó la fecha inicial válida del control nativo, el rechazo de ocho días de antigüedad conservando los campos y enfocando el resumen de errores, el registro sin foto y la primera entrega posterior a siete días. Formulario y Tubo se revisaron en ambos temas a 320, 390, 768 y 1280 px sin desbordamiento de página; Tab conserva foco visible. No se afirma una auditoría completa de lector de pantalla o zoom de texto. La aplicación de revisión conserva la misma base poblada y sus accesos.
