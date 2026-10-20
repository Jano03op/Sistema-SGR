# Asignación y entrega de actividades

El Delegado usa **Asignar actividad** (`/actividades/asignar/`). Solo puede
seleccionar Funcionarios activos de su delegación e ítems activos compatibles
con el cargo y delegación del destinatario. La fecha debe estar en un período
abierto. La asignación crea una `Actividad`, no una aprobación ni una evidencia.

El Funcionario ve la asignación en **Mis actividades** y usa **Entregar evidencia**
(`/actividades/<id>/entregar/`). Solo su dueño puede entregar la primera foto,
y únicamente mientras la fecha siga en un período abierto. La imagen usa los
mismos validadores del registro habitual. Una entrega repetida no reemplaza la
foto: después se usan la revisión y corrección existentes. El registro propio
sigue requiriendo foto desde el inicio.

## Responsabilidades

- `formularios.py`: entradas explícitas; nunca recibe estado ni validador.
- `selectores.py`: destinatarios e ítems dentro de la delegación.
- `servicios.py`: casos de uso transaccionales con identidad persistida.
- `models.py`: reglas canónicas de código, compatibilidad, fechas, imágenes,
  revisión e historial. `asignada_por` es procedencia opcional no editable,
  no una segunda fuente de autorización o aprobación.
- `views.py`: autorización por rol y sesión existente, alcance HTTP, formulario
  y presentación; las rutas anteriores conservan su flujo.

Coordinador y Administrador no reciben acceso a estas operaciones ni a fotos.
La edición de metas, períodos y el portal visual se entregan en unidades separadas.

Una entrega que compite con otra escritura devuelve HTTP 409 cuando la base
rechaza la unicidad o informa bloqueo/conflicto de serialización. El usuario debe
recargar antes de reintentar. La relación uno-a-uno impide dos evidencias de la
misma actividad; no se presupone que SQLite proporcione bloqueos de fila.
Una repetición posterior ya visible se mantiene fuera del alcance de la ruta (404).
Las pruebas de conflicto inyectan errores de base en el límite de persistencia;
no constituyen una prueba de planificación concurrente real del motor.
