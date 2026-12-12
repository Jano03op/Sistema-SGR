# Revisados dentro de la mesa de despacho
Vista de consulta de actividades ya validadas en el mismo split-view de Revisión, sin tocar la cola operativa ni las reglas de puntaje.

## Specs
- S1: «Mantén `Todas` exclusivamente para pendientes: el contador principal del encabezado (`X actividades en la cola`) y la pestaña `Todas` deben seguir sumando solo `Por verificar` + `Puntaje pendiente`. Nunca mezcles actividades ya revisadas dentro de `Todas`.»
- S2: «Agrega la pestaña `Revisados` con separación visual»; «En las filas de la pestaña `Revisados`, reemplaza el badge de pendiente por el badge del resultado registrado (`Puntúa`, `No puntúa`, `Corrección solicitada` / `Aprobada`) con fecha de decisión.»
- S3: «Al seleccionar una actividad desde `Revisados`, reutiliza la misma ficha limpia»; «Oculta las acciones de modificación: no muestres el formulario de `Puntúa / No puntúa`, ni `Solicitar corrección`, ni el botón sticky `Guardar y siguiente`.»; «Muestra un bloque compacto de "Decisión registrada"» con «Resultado de evidencia y decisión de puntaje», «Fecha/hora de la decisión y nombre del delegado que validó», «Observación registrada».
- S4: «Permite usar la barra de búsqueda y el selector de Funcionario también sobre `Revisados`.»; «habilita filtros relevantes cuando `Revisados` esté activo (por ejemplo: Resultado y Período), ordenando por defecto de la decisión más reciente a la más antigua.»
- S5: «Mantén el botón secundario `Historial de validaciones` en el encabezado superior derecho únicamente como acceso a la vista tabular completa de auditoría.»

## Tasks
- T1 [S1] Hecho — `Todas` filtra a evidencia+puntaje y su contador suma solo esos dos estados. commit: pendiente.
- T2 [S2] Hecho — pestañas `Pendientes (X) | Revisados (Y)`, filas con `Puntúa`/`No puntúa`/`Corrección solicitada` y fecha de decisión. commit: pendiente.
- T3 [S3] Hecho — ficha de solo lectura con tarjeta `Decisión registrada` (resultado, fechas, delegado, observación) y sin formularios ni botón sticky. commit: pendiente.
- T4 [S4] Hecho — búsqueda, funcionario, `Resultado` y `Período` sobre revisados; orden por decisión más reciente. commit: pendiente.
- T5 [S5] Hecho — documentación y verificación. commit: pendiente.

Evidencia: 54 pruebas de Revisión en verde, incluido `test_revision_revisados`; navegador a 1406×803 con 2 pendientes y 2 revisadas: contadores 2/2, triaje 2/1/1, ficha sin formulario ni acciones, tarjeta con delegado y `Sin observaciones`.

## Log
- L1: «Integra una vista de **Revisados** dentro del mismo split-view de **Revisión** (`/actividades/validacion/`) para consultar actividades ya validadas sin salir de la pantalla, manteniendo intacta la cola operativa pendiente y las reglas de negocio actuales.» (solicitud completa en S1-S5)
