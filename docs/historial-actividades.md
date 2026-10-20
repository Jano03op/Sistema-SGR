# Historial de cambios de las actividades (RF-036)

Cada actividad tiene una línea de tiempo con **qué ocurrió, quién lo hizo y cuándo**. Es un registro que solo se
agrega: no se edita ni se borra (`CambioActividad.save` rechaza actualizaciones y `delete` está bloqueado).

## Qué se registra

| Cambio | Cuándo ocurre | Quién figura |
|---|---|---|
| Actividad registrada | El Funcionario registra una actividad (con su foto) | El Funcionario |
| Actividad asignada | El Delegado asigna una actividad a un Funcionario de su delegación | El Delegado |
| Datos modificados | Cambia la descripción, la acción, el contacto, el teléfono, la fecha, el ítem, la marca de agenda o el funcionario | Sin identificar, salvo que quien guarda fije `actividad._actor_cambio` |
| Evidencia entregada | Se crea la evidencia (al registrar o en la entrega posterior de una asignación) | El Funcionario dueño |
| Evidencia corregida | El dueño reenvía la foto de una evidencia rechazada | El Funcionario dueño |
| Evidencia aprobada | El Delegado aprueba | El Delegado |
| Evidencia rechazada | El Delegado rechaza; queda el motivo | El Delegado |

En «Datos modificados» se guarda el antes y el después de **cada campo que cambió** (con el nombre del ítem y del
funcionario, no sus identificadores). Guardar sin cambios no registra nada. No se guardan fotos ni nombres de archivo.

## Dónde se ve

- **Historial de cambios** (`/actividades/cambios/`, menú de Funcionario y Delegado): lista paginada de 20, con búsqueda por
  código y filtro por tipo de cambio. El Funcionario ve lo suyo; el Delegado, lo de su delegación.
- **Historial de una actividad** (`/actividades/<id>/historial/`): línea de tiempo con el detalle. También se llega desde
  «Mis actividades», la cola de validación y el historial de validaciones.
- Una actividad fuera del alcance responde **404**, igual que las fotos. Coordinador y Administrador reciben **403**: la
  política vigente es que solo ven agregados, sin filas individuales (puede revisarse si el equipo lo decide).
- `/admin/` lo muestra en solo lectura.

## Cómo se alimenta

`actividades/senales.py` escucha el guardado de `Actividad`, `Evidencia` y `Validacion` (se conecta en
`ActividadesConfig.ready`). **No se modificó ningún flujo existente**: registrar, asignar, entregar, corregir y validar
funcionan igual y el historial se escribe en la misma transacción. Las aprobaciones y rechazos salen de `Validacion`,
porque la decisión actualiza la evidencia con `QuerySet.update` (que no emite señales) y luego crea la validación.

- Modelo y lectura: `actividades/historial.py` (`CambioActividad`, migración `0004_cambioactividad`).
- Pantallas: `actividades/vistas_historial.py` y `templates/actividades/cambios.html`, `historial_actividad.html`.
- Pruebas: `actividades/tests/test_historial.py` y `test_paginacion.py`.

## Límites

- Las escrituras masivas que evitan `save()` (`bulk_create`, `bulk_update`, `QuerySet.update`) no generan cambios. La
  demostración (`crear_usuarios_demo`) los crea a propósito para poblar la pantalla.
- Quien modifica los datos no viaja en el modelo: hoy ningún flujo permite editar una actividad, así que «Datos
  modificados» solo aparece por correcciones hechas fuera de las pantallas (admin o consola).
- No reemplaza una auditoría general del sistema (cuentas, pautas, períodos).
