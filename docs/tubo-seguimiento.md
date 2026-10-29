# Seguimiento de solicitudes futuras

Las solicitudes mantienen contacto, junta de vecinos, fecha límite, responsable y avances sin registrar actividades cumplidas. Solo el responsable y el delegado de su delegación pueden abrir sus detalles o fotos; los roles globales no tienen acceso a esos datos.

## Enviar y verificar un resultado

1. El funcionario responsable activo abre su solicitud y usa **Enviar foto para verificar** (JPG, PNG o WEBP, hasta 5 MB).
2. La solicitud queda **Por verificar**. Todavía no suma a las metas. No admite cambios de avance, reasignación ni otra foto mientras espera revisión.
3. El delegado activo de la misma delegación abre **Ver foto protegida** y guarda su decisión.
   - **Rechazar** exige motivo, lo deja en el historial y devuelve la solicitud a **En proceso**. Si falta el motivo, el error aparece junto al campo en la misma vista; se conserva la decisión seleccionada y no cambia la solicitud. El responsable puede enviar otra foto.
   - **Aprobar** requiere que hoy pertenezca a un período abierto y que el responsable y el ítem sigan siendo compatibles. Crea una única actividad con fecha de aprobación, evidencia aprobada y validación canónica. Desde entonces queda **Realizado** y suma a las metas existentes.

Las fotos se entregan por una ruta autenticada, nunca por enlaces MEDIA. El historial conserva los rechazos y la aprobación. Las decisiones o entregas con una revisión obsoleta muestran «La solicitud cambió. Recargue antes de reintentar.» y no cambian la solicitud ni sus contadores. Recargue antes de reintentar; no se puede aprobar dos veces.

Las actividades y evidencias anteriores conservan sus rutas y reglas. Este flujo no convierte la fecha límite en fecha de cumplimiento ni cuenta solicitudes antes de aprobarlas.

## Verificación funcional

La suite completa pasó 583 pruebas. La verificación independiente pasó 19 pruebas aisladas de permisos, decisiones y conteos. La comparación con la base anterior conservó los resultados de 41 consultas HTTP históricas. Ego Lite verificó avisos, filtro de vencimiento, foto protegida, aprobación y avance de metas de 1/2 (50 %), usando una base descartable. No se migraron bases de uso ni se publicaron cambios.

## Evidencia T2 (S1–S4)

Las pruebas HTTP aisladas cubren envío, protección de archivos, rechazo y reenvío, revisión obsoleta, bloqueo de avance/reasignación y período cerrado. Consultan también actividades, historial de validaciones y metas por cargo: el avance pasa de 0/2 a 1/2 solo al aprobar, sin duplicarse al reintentar. No se aplican migraciones a bases reales o demo.

## Consultar el Tubo y los plazos (T3, S1–S4)

Desde **Mis actividades**, **Mi cumplimiento**, **Registrar actividad** o **Asignar actividad**, use **Ingresar solicitud futura** para compromisos aún no realizados. El delegado puede asignar la solicitud en ese ingreso. Los formularios antiguos siguen disponibles sin cambios de funcionamiento.

En **El Tubo**, las solicitudes aparecen primero y las **Actividades ya registradas** permanecen debajo. Las solicitudes se ordenan por fecha límite ascendente y se paginan de 20 en 20. El responsable ve solo las suyas; el delegado ve las de su delegación y puede abrir el detalle para avanzar, reasignar o revisar la foto según el estado. Coordinador y administrador reciben exclusivamente cantidades por estado y plazo, sin enlaces de detalle ni datos personales.

- **Vencida**: fecha límite anterior a hoy.
- **Por vencer**: desde hoy hasta siete días inclusive.
- **En plazo**: más de siete días.
- **Realizado**: sin alerta, aunque la fecha límite haya pasado.

Los avisos muestran cantidades en todo el alcance autorizado, incluso al filtrar la lista. El detalle también muestra el plazo con texto, no solo color. **Por verificar** conserva las alertas mientras espera decisión. Ninguna solicitud suma a las metas antes de aprobar la foto.

Los filtros operativos usan `solicitud_estado` (`ingresado`, `pendiente`, `en_proceso`, `por_verificar`, `realizado`) y `solicitud_urgencia` (`vencida`, `por_vencer`, `en_plazo`, `realizado`). Vacío significa todos. `solicitud_pagina` exige un entero positivo; una página superior al total muestra la última. Valores inválidos responden HTTP 400. Estos parámetros no reutilizan `estado`, `item`, `funcionario`, `codigo` ni `pagina` del listado histórico. El paginador conserva el período y los demás parámetros; aplicar filtros de solicitudes reinicia solo su página.

La fecha límite y los avisos son independientes del período seleccionado, incluso sin período abierto. El período sigue limitando solo las actividades registradas y las metas. Las pruebas HTTP de `agenda.test_seguimiento` cubren límites de fechas, roles, filtros inválidos, orden, paginación, enlaces y conservación de consultas históricas. No sustituyen la suite completa ni la comprobación visual en navegador, a cargo de la verificación final. Se mantiene el trabajo exclusivamente en main, sin publicación.
