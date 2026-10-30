# Decidir el puntaje de una actividad

La aprobación de evidencia y la decisión de puntaje son independientes. Una actividad histórica queda sin decisión y no puntúa hasta que el delegado la revise.

## Camino de revisión

1. El funcionario declara si la gestión es ejecución o preparación y si el beneficiario es el delegado u otra persona.
2. El delegado abre **Cola de validación → Actividades aprobadas pendientes de decisión de puntaje**, confirma la clasificación y decide si puntúa.
3. La decisión queda en el historial. Solo se admite dentro de un período abierto; una pantalla desactualizada debe recargarse. Si dos revisiones coinciden o hay contención de SQLite, se muestra un conflicto 409: recargue y compruebe la decisión antes de reintentar.

Las preparaciones, las gestiones cuyo beneficiario es el delegado y las que no tienen nombre o teléfono no pueden puntuar. Los registros y sus evidencias se conservan. Un ítem sin meta del período aporta cero. Los conteos operativos de evidencia aprobada siguen incluyendo actividades no puntuables.

En una solicitud futura asignada por el delegado, el funcionario responsable declara el tipo y el beneficiario al enviar la foto; si faltan, debe completarlos antes de enviarla. Las declaraciones de solicitudes futuras se conservan al convertirlas en actividad. Los datos históricos desconocidos no se deducen del texto: el delegado debe confirmarlos antes de decidir.
