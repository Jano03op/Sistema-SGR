# Gestionar pautas y períodos

## Delegado: pauta de su delegación

Abra **Pautas y metas** (`/indicadores/pautas/`), seleccione cargo activo y período abierto y pulse **Consultar pauta** antes de editar. Solo una cuenta Delegado persistida y activa, de delegación activa, puede consultar y guardar.

Envíe todas las metas actuales del grupo. Puede agregar filas; no se admite eliminar metas existentes ni referenciar metas de otro cargo, período o delegación. Cada nombre debe tener 1–60 caracteres tras quitar espacios exteriores y ser único en la pauta sin distinguir mayúsculas. Cada objetivo es entero desde 1 y cada peso entero entre 1 y 100; el conjunto debe sumar exactamente 100. Una fila adicional completamente vacía se ignora.

Guardar permite redistribuir pesos y cambiar objetivos de forma atómica. Los nombres de los ítems existentes son de solo lectura: un intento de cambiarlos devuelve HTTP 400 con «El nombre de un ítem existente no se puede cambiar desde la pauta.». No se reasignan metas a otros ítems; las actividades aprobadas siguen contribuyendo al mismo ítem. Solo las filas nuevas permiten escribir un nombre. Una referencia de meta omitida o vacía indica una fila nueva; cero, negativos y referencias ajenas se rechazan sin cambios. No se desactivan ítems históricos ni se reinician otros grupos. La pauta admite hasta 100 filas (cada una pesa al menos 1).

## Administrador: períodos

Abra **Períodos** (`/indicadores/periodos/`). Puede crear, cerrar o abrir períodos. Se ejecuta `Periodo.full_clean`: inicio no posterior al fin, ningún día compartido con otro período y solo uno abierto. Cierre el actual antes de abrir el siguiente. No se editan fechas de períodos existentes ni se borran registros.

## Límites técnicos

Formularios validan entradas, selectores acotan consultas y servicios revalidan identidad y referencias dentro de transacciones; vistas solo coordinan HTTP. Un fallo devuelve HTTP 400 con «No se guardó» sin cambios parciales; rol no autorizado devuelve 403 (sesión inactiva puede redirigir al acceso). Solo se admiten GET/POST y acciones explícitas. No hay nuevos ajustes de umbrales.

Se reutilizan Item.save y sus validadores, MetaItem.full_clean sobre el estado final de la pauta y Periodo.full_clean. Los bloqueos de filas dependen del motor: no constituyen una nueva garantía de concurrencia entre motores. Un conflicto de base de datos devuelve un error controlado para recargar; no se reintenta silenciosamente. Las rutas y operaciones de actividades siguen siendo canónicas y no cambian.
