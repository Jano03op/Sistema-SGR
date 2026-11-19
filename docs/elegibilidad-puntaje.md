# Decidir el puntaje de una actividad

La aprobación de evidencia y la decisión de puntaje son independientes. Una actividad histórica queda sin decisión y no puntúa hasta que el delegado la revise.

## Camino de revisión

1. El funcionario declara si la gestión es ejecución o preparación y si el beneficiario es el delegado u otra persona.
2. El delegado abre **Cola de validación → Actividades aprobadas pendientes de decisión de puntaje**, confirma la clasificación y decide si puntúa.
3. La decisión queda en el historial. Solo se admite dentro de un período abierto; una pantalla desactualizada debe recargarse. Si dos revisiones coinciden o hay contención de SQLite, se muestra un conflicto 409: recargue y compruebe la decisión antes de reintentar.

Las preparaciones, las gestiones cuyo beneficiario es el delegado y las que no tienen nombre o teléfono no pueden puntuar. Los registros y sus evidencias se conservan. Los conteos operativos de evidencia aprobada siguen incluyendo actividades no puntuables.

## Qué hace puntuable a una actividad

Una actividad aporta al avance solo cuando el funcionario que la registró tiene su **asignación propia** (`AsignacionMetaFuncionario`) con el ítem de la actividad y un período que cubra la fecha de la actividad, y esa fila sigue perteneciendo a su cargo y delegación **vigentes** (la misma comparación contra la fila actual del usuario que usa la API de asignaciones).

- La plantilla por cargo (`MetaItem`) no habilita el puntaje. Sigue siendo la referencia compartida de pautas y metas.
- La asignación de otro funcionario no aporta, aunque sea el mismo ítem y período.
- Una asignación de un período que no cubre la fecha de la actividad no aporta.
- Una asignación de un alcance anterior no aporta después de un traslado de cargo o delegación: queda como historial.
- Sin asignación propia el aporte es cero: no se usa la plantilla como respaldo ni se reparte la meta entre compañeros.

Las exclusiones por evidencia, decisión y contacto se suman a esa condición y no cambian: sin decisión de puntaje (o con decisión negativa), con tipo o beneficiario excluido, con corrección activa, sin evidencia aprobada o sin nombre o teléfono, la actividad no puntúa aunque la asignación exista.

La ausencia de asignación no borra nada: las actividades, sus evidencias, la decisión de puntaje, los contadores y el historial quedan guardados tal como estaban; solo dejan de aportar mientras no exista la meta propia.

En una solicitud futura asignada por el delegado, el funcionario responsable declara el tipo y el beneficiario al enviar la foto; si faltan, debe completarlos antes de enviarla. Las declaraciones de solicitudes futuras se conservan al convertirlas en actividad. Los datos históricos desconocidos no se deducen del texto: el delegado debe confirmarlos antes de decidir.
