# Asignaciones trimestrales por funcionario

Modelo, copia inicial y API de gestión para que cada funcionario tenga su propia
asignación trimestral con «Cantidad exigida.» y «Ponderación individual.» (S1-S3), sobre
las fechas exactas del período abierto y con «Copiar como punto de partida — recomendado»
(S6-S7). La meta por cargo (`MetaItem`) se conserva como plantilla; los ajustes
personales no se sincronizan con ella. Desde T2a la asignación propia también define qué
actividad aporta al avance y, desde T2b, `perfil` y `equipo_delegacion` calculan con las
filas y los avances propios de cada persona (el total del equipo es el promedio de los
totales individuales). Desde T2c los resúmenes globales y la semilla de demostración
usan esa misma base personal; la pantalla de gestión llega en T3.

## Ruta rápida

1. La tabla nueva es `AsignacionMetaFuncionario` (`funcionario`, `item`, `periodo`,
   `objetivo`, `peso`, `actualizado_por`, `actualizado_en`): una fila por funcionario,
   ítem y período, con clave única.
2. La migración `indicadores/0002_asignacion_meta_funcionario.py` crea el esquema y
   `indicadores/0003_copiar_metas_periodo_abierto.py` copia la plantilla del período
   abierto a cada funcionario activo de ese cargo y delegación, con la cantidad y el peso
   exactos, una sola vez. Son migraciones separadas: la copia es solo datos y atómica.
3. Las escrituras se hacen con `indicadores.asignaciones.guardar_asignaciones(...)` y la
   lectura con `leer_asignaciones(...)`; ver *API pública*.

## Decisiones

| Tema | Decisión |
|------|----------|
| Identidad | Única por `(funcionario, item, periodo)`. Dos funcionarios pueden tener cantidades y pesos distintos para el mismo ítem y período. |
| Cantidad exigida | Entero positivo (mínimo 1). No se reparte entre compañeros. |
| Ponderación | Entero de 1 a 100. El modelo valida que la suma vigente por funcionario y período no pase de 100; el guardado exige exactamente 100 %. |
| Alcance vigente | La lectura, el guardado, la copia y el presupuesto del modelo consideran solo las filas cuyo ítem pertenece al cargo y la delegación **actuales** del funcionario. Un traslado conserva las filas anteriores como historial: no se exponen, no se borran, no bloquean el conjunto nuevo y no consumen ponderación. |
| Plantilla | `MetaItem` queda intacta como plantilla por cargo/delegación/período: no se borran campos, filas ni aprobaciones anteriores. La plantilla no habilita el puntaje por sí sola. |
| Qué aporta | Una actividad aporta al avance solo si quien la registró tiene su asignación para el ítem de la actividad y un período que cubra la fecha, y la fila sigue en su cargo y delegación vigentes. La asignación de otro funcionario, la de un período que no cubre la fecha y la de un alcance anterior tras un traslado no aportan. |
| Sin asignación | Si no hay asignación propia, el aporte es cero y no se usa la plantilla como respaldo. Los registros aprobados, las evidencias, las decisiones de puntaje, los contadores y el historial quedan guardados sin cambios: solo dejan de sumar. |
| Copia inicial | Copia los valores tal cual (10 y 60 % siguen siendo 10 y 60 % para cada persona), incluidos los pesos fijos de ítems inactivos que la plantilla conserva. Solo el período abierto; nunca períodos cerrados. |
| Idempotencia | Volver a ejecutar la copia no duplica filas ni sobrescribe ajustes: un funcionario con filas propias compatibles vigentes en ese período no se toca. Un funcionario nuevo recibe la copia al ejecutarla de nuevo. |
| Auditoría | Las filas copiadas no atribuyen autor humano (`actualizado_por` nulo); el autor aparece cuando se guardan valores concretos. |
| Alcance de escritura | Delegado: su delegación activa. Administrador: la delegación que elija. Funcionario y Coordinador no escriben. El funcionario destinatario debe estar activo y su cargo activo, como en la gestión de metas por cargo. |
| Alcance de lectura | Funcionario: solo lo propio. Delegado: su delegación. Administrador: la delegación elegida o cualquier funcionario activo. |
| Permisos | Se revalidan bajo bloqueo: la capacidad `indicadores` y el rol/ delegación se leen de nuevo antes de escribir, no del formulario. |
| Transacción | Se valida el envío completo, se escribe todo junto y recién entonces se valida el estado final; redistribuir 40/60 a 70/30 no produce un exceso transitorio y un error revierte el conjunto completo. |
| Migración de datos | `0003` es solo datos y atómica: antes de escribir valida la plantilla de origen (cantidad ≥ 1, ponderación 1-100 y suma ≤ 100 % por cargo/delegación/período) y, si algún grupo legacy no cumple, falla con el detalle sin normalizar, omitir ni borrar filas. El esquema de `0002` ya aplicado con la tabla vacía es un estado recuperable. |
| Cálculo personal | Evidencias aprobadas por ítem de esa persona, nunca el avance compartido del cargo. `perfil` las cuenta sobre sus propias actividades, `equipo_delegacion` sobre cada miembro del equipo y `resumen_global`/`agenda.resumenes` combinan las filas vigentes de cada persona en una sola consulta (`filas_propias`, junto con `avances_propios`). El cargo y la delegación promedian esos resultados individuales. |
| Semilla de demostración | `crear_usuarios_demo` crea, después de las cuentas, la asignación propia de cada Funcionario demo con los mismos ítems, cantidades y pesos de la pauta de su cargo, sin repartir la cantidad del cargo y sin autor humano. Su guarda de datos ajenos rechaza la base si ya tiene asignaciones personales fuera de esa semilla; `--limpiar` borra primero las asignaciones demo para respetar las claves `PROTECT`. |
| Fuera de alcance | La pantalla de gestión de asignaciones y la etiqueta de la base personal llegan en T3; la fórmula del tope de 120 % no cambia. |

## API pública

```python
from indicadores.asignaciones import (
    asignaciones_de, mapa_asignaciones, leer_asignaciones,
    guardar_asignaciones, copiar_asignaciones_iniciales,
)

asignaciones_de(funcionario, periodo)              # queryset ordenado por nombre de ítem
mapa_asignaciones(funcionario, periodo)            # {item_id: fila} de esa persona y período
leer_asignaciones(actor, funcionario, periodo, delegacion=None)   # lectura con alcance
guardar_asignaciones(actor, funcionario, periodo, valores, delegacion=None)
copiar_asignaciones_iniciales(actor, periodo=None, delegacion=None)
```

- `valores` es `{item_id: (peso, cantidad)}` y representa el conjunto completo del
  funcionario en ese período.
- Se rechaza sin dejar filas ni cambiar valores: ítems inexistentes, inactivos, de otro
  cargo o de otra delegación; ponderaciones fuera de 1-100; cantidades no positivas;
  sumas distintas de 100 %; ítems asignados que se intentan dejar vacíos; períodos
  cerrados; funcionarios ajenos o inactivos; cargos inactivos; actores sin permiso o con
  permiso revocado.
- Tras un traslado, el Delegado anterior pierde el acceso, el del destino opera con los
  ítems del alcance nuevo y una instancia leída antes del traslado no amplía el alcance:
  el filtro compara cargo y delegación contra la fila vigente del usuario en la base.
  La autorización también permanece dentro del QuerySet: un traslado antes de evaluarlo
  no expone los datos del destino al Delegado anterior ni a una selección administrativa
  de la delegación anterior; la lectura propia y la global autorizada siguen vigentes.
- `guardar_asignaciones` devuelve las filas guardadas y conserva sus identificadores al
  redistribuir pesos. `copiar_asignaciones_iniciales` devuelve solo las filas creadas.
- Las filas exponen `item`, `item_id`, `objetivo` y `peso`, los mismos atributos que ya
  consume `agenda.cumplimiento.calcular_filas`.

## Comprobación

Con `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, `PYTHONDONTWRITEBYTECODE=1`,
`DJANGO_DB_NAME=:memory:`, `DJANGO_DEBUG=1` y `DJANGO_MAIL_MODE=console`:

- `python manage.py test indicadores.tests.test_modelo_asignaciones_funcionario indicadores.tests.test_lectura_asignaciones_funcionario indicadores.tests.test_asignaciones_funcionario indicadores.tests.test_copia_asignaciones_funcionario indicadores.tests.test_migracion_asignaciones_funcionario --verbosity 1`: 32 pruebas correctas.
- `python manage.py test indicadores --verbosity 1`: 86 pruebas correctas antes de agregar
  el último caso de lectura diferida; después se verificaron los seis casos de lectura
  y el conjunto focalizado de 32. No se afirma una nueva ejecución completa de Indicadores.
- `python manage.py test agenda.tests.test_portal.CalculoIndividualTests --verbosity 1`: 5
  pruebas por HTTP de `perfil` y `equipo_delegacion`: metas propias distintas en el mismo
  cargo, persona sin asignación propia, tope de 120 % por persona, traslado sin avance
  resucitado y promedio de resultados individuales en el tablero.
- `python manage.py test agenda.tests.test_resumenes --verbosity 1`: 7 pruebas por HTTP de
  las páginas globales: promedio de resultados individuales en cargo y delegación,
  persona sin asignación que aporta cero, ajuste individual, orden, período vacío y
  consultas constantes.
- `python manage.py test agenda.tests.test_complementos --verbosity 1`: 15 pruebas
  correctas, incluidas la semilla de asignaciones demo, la guarda de datos ajenos frente
  a asignaciones personales y el reset con `--limpiar`.
- `python manage.py test agenda.tests.test_portal --verbosity 1`: 24 pruebas correctas;
  los dos casos adaptados al resultado individual afirman 13 % y 38 %.
- `python manage.py test agenda cuentas --verbosity 1`: 569 pruebas correctas.
- `python manage.py check`: sin incidencias.
- `python manage.py makemigrations --check --dry-run`: sin cambios pendientes.

Las pruebas de migración reconstruyen el estado previo de `indicadores` (0002, solo
esquema) con las hojas actuales de las demás aplicaciones, siembran plantillas en un
período abierto y otro cerrado, aplican `0003` y comprueban los valores copiados por
persona, la ausencia de copia retroactiva y que las filas históricas queden idénticas.
Otro caso siembra un grupo legacy sobre 100 % por el ORM histórico: `0003` falla, la
tabla de asignaciones queda vacía sin filas parciales y la plantilla no cambia.

Las pruebas están organizadas por comportamiento público, no por tipo de archivo:
`test_modelo_...` (modelo y esquema), `test_lectura_...` (API de lectura),
`test_asignaciones_...` (escritura transaccional), `test_copia_...` (copia explícita) y
`test_migracion_...` (migraciones de datos), con datos compartidos en
`indicadores/tests/asignaciones_fixtures.py`.

## Checklist

- [ ] Cada funcionario tiene cantidad y ponderación propias, sin repartir entre compañeros.
- [ ] La copia inicial usa solo el período abierto y no crea filas en períodos cerrados.
- [ ] Las plantillas, actividades, evidencias, cupos y contadores quedan sin cambios.
- [ ] Un usuario sin permiso o fuera de alcance no puede leer ni escribir asignaciones ajenas.
- [ ] Un envío rechazado no deja filas parciales ni modifica valores anteriores.
- [ ] Un traslado de cargo o delegación no expone, borra ni bloquea con filas del alcance anterior.
- [ ] Una plantilla legacy inválida impide la copia sin escribir filas ni normalizar datos.

## Siguiente paso

- T3: pantalla de gestión por funcionario, su ayuda y la etiqueta de la base personal.
