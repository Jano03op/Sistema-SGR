# Organizaciones comunitarias: verificación funcional local completada

El mantenedor está implementado y verificado localmente mediante pruebas HTTP, comprobación independiente y recorrido de navegador completado con prueba manual del usuario. El cierre de commits y evaluación nativa se registra aparte; esto no completa toda la Evaluación 3.

## Alcance implementado

- Catálogo común con nombre único global y delegación responsable.
- Administrador: administra todo; Delegado: consulta todo y administra sus organizaciones; Funcionario: solo consulta.
- Alta, búsqueda, filtros de delegación/estado, edición y desactivación/reactivación sin eliminar registros.
- Identidad normalizada que ignora mayúsculas y espacios sobrantes, también entre delegaciones y registros inactivos.
- Sin importación ni vínculos nuevos a solicitudes o actividades; la selección en gestiones queda para otra unidad.
- Uso y límites en [guía del mantenedor](../../organizaciones-comunitarias.md).

## Evidencia observada

Destino: `.venv/eval3-next`, base `6dddb93`, con cambios previos preservados.
Pruebas sobre SQLite en memoria, sin migrar bases compartidas ni EC2.

| Comprobación | Resultado |
| --- | --- |
| Primera implementación | RED: cinco fallos de rutas ausentes; no representa RED individual de cada regla. |
| Cobertura ampliada | Pruebas de comportamiento existente; sin RED de producto inventado. |
| Focalizadas del autor | 41 aprobadas en 3,075 s. |
| Repetición del coordinador | 41 aprobadas en 2,973 s; `manage.py check` sin problemas. |
| Suite completa | **826 aprobadas en 299,391 s**, salida 0. |
| Verificación independiente aislada | 41 aprobadas en 4,081 s; check y migración dry-run sin cambios. |
| Restricción UNIQUE real | HTTP con prevalidación obsoleta simulada rechaza duplicado en SQLite; sin nuevas filas y la siguiente alta válida funciona. No demuestra una carrera simultánea de dos solicitudes. |

La revisión independiente corroboró las guardas y la identidad; no demostró un acceso indebido o una falla de unicidad.
Su observación sobre campos extra `activa` ignorados no se admitió como bloqueo: no existe un requisito de rechazar campos desconocidos y las pruebas conservan que el estado cambia solo por sus acciones específicas.

## Navegador: evidencia y prueba pendiente

- Primer servidor ficticio no arrancó por validación de similitud de contraseña; no llegó a probar la aplicación.
- Nueva unidad aislada autorizada por el usuario, con fixture corregida: acceso del Administrador, navegación, rechazo de nombre en blanco, alta y renombrado aprobados.
- Filtros combinados y limpieza aprobados; cancelar desactivación conserva estado y confirmar desactiva sin borrar la fila.
- Filtro de inactivos aprobado y confirmación de activación mostrada.
- La siguiente ejecución del navegador terminó por timeout de 40 s sin salida: **no se conoce su resultado**. No se repitió ni se reclamó éxito de acciones posibles tardías.
- Faltan observación de reactivación final, rechazo de duplicado en navegador, recorrido de Delegado/Funcionario y estructura a 1400/390 px. Esas reglas tienen pruebas HTTP, pero no reemplazan la evidencia de navegador pendiente.
- TaskSpace 7 quedó sin finalizar por error; el servidor ficticio de aquella ejecución fue detenido. No se modificaron datos reales.

## Prueba manual guiada autorizada

El usuario eligió «vamos con la prueba manual». Se prepara una fixture nueva en `http://127.0.0.1:8876`, con SQLite en memoria y servidor limitado a 30 minutos; no es la base real ni reutiliza las mutaciones de la automatización anterior.

Resultados **confirmados explícitamente por el usuario**, en respuesta a los cinco casos de la guía:

1. Administrador: activar `Club Histórico`; la misma fila cambia de Inactiva a Activa.
2. Administrador: intentar crear `  JUNTA   SUR  ` con responsable Norte; mostrar `Ya existe una organización con ese nombre.` sin agregar otra organización.
3. Delegado Norte: ver organizaciones de Norte y Sur, con controles de edición/estado solo en las de Norte; no poder elegir otra responsable al crear.
4. Funcionario: consultar la lista sin Nueva organización, Editar, Activar o Desactivar.
5. Revisar la pantalla a 1400 y 390 px: controles utilizables, sin superposición o desbordamiento horizontal de la página; la tabla puede desplazarse dentro de su contenedor.

Respuesta del usuario, textual: «1 ok, 2 ok, 3 ok, 4 ok, 5 ok.»

Los cinco casos se dan por comprobados mediante esa prueba manual. No se atribuyen al agente capturas, medidas exactas del DOM o automatización adicionales. El servidor ficticio fue detenido al recibir los resultados.

## Límites de entrega

MySQL, carrera simultánea de dos solicitudes, importación, selección en gestiones y EC2 no verificados ni ejecutados.
La evaluación nativa sigue sin dictamen por el alcance con archivos sin seguimiento; no hay linaje, aprobación o recibo.
El usuario eligió `feature-branch-chain`; el cierre de las unidades locales está en curso, sin PR, push ni publicación.
La verificación funcional ya está completa. La prueba de navegador automatizada quedó parcial históricamente; la prueba manual explícita completa los cinco casos restantes, no inventa un resultado del lote que terminó por timeout.
