# Registro de beneficios para infancias

Módulo `beneficios`: registra inscripciones de menores a los regalos de una festividad, controla que el mismo RUT no se inscriba dos veces entre delegaciones, asigna el trabajo al Funcionario, registra la entrega y confirma el puntaje del Delegado.

Las reglas de negocio, requisitos y casos de prueba que este documento resume están en [requerimientos de beneficios y festividades](requerimientos-beneficios-festividades.md); ese documento manda ante cualquier duda. Este describe **lo implementado**.

## Qué hace

Reemplaza el formulario externo y la planilla: la inscripción queda en el sistema con su estado, su responsable y su constancia, y el proceso es independiente del cupo diario y del cierre semanal (RN-19). Es un proceso separado porque inscribir y entregar un regalo no es una actividad de gestión: solo comparte el catálogo de ítems cuando el Delegado confirma el punto.

Las pantallas viven en `beneficios/urls.py` y la entrada **Beneficios** aparece en los cuatro menús por rol. Un despliegue que quite `beneficios` de `INSTALLED_APPS` o de `config/urls.py` rompe esa navegación.

| Pantalla | Nombre de ruta | Qué hace |
| --- | --- | --- |
| Listado | `beneficios:inscripcion_listado` | Inscripciones del alcance del actor, con filtros combinables, búsqueda por RUT o nombre y RUT enmascarado |
| Alta | `beneficios:inscripcion_crear` | Inscripción de un menor en una festividad dentro de su ventana |
| Detalle | `beneficios:inscripcion_detalle` | Datos del registro, RUT según visibilidad, acciones disponibles |
| Asignar | `beneficios:inscripcion_asignar` | Delegado asigna a un Funcionario de su delegación |
| Validar · Entregar · Anular | `beneficios:inscripcion_validar`, `…_entregar`, `…_anular` | Cambios de estado auditados |
| Confirmar puntaje | `beneficios:inscripcion_confirmar_puntaje` | Delegado elige el ítem y deriva la actividad |
| Reporte | `beneficios:reporte` | Agregados de una festividad, sin datos personales |

## Entidades

| Entidad | Contenido | Notas |
| --- | --- | --- |
| `Festividad` | Nombre, año, fecha del evento, apertura y cierre de inscripción, cupo opcional, activa | Nombre único por año. La fecha del evento puede quedar después del cierre |
| `CupoDelegacion` | Festividad, delegación y límite | Convive con el cupo global; no consume cupo diario |
| `RangoEdad` | Nombre, `valor` (edad mínima) y activo | Catálogo cerrado, sin texto libre |
| `TramoRSH` | Nombre, `valor` (porcentaje) y activo | Catálogo cerrado, sin texto libre |
| `Inscripcion` | Festividad, delegación, persona, rango de edad, género, folio RSH, tramo RSH, agrupación, teléfono, correo, código, actor y fecha de alta, Funcionario asignado, quién asignó y cuándo, estado, entrega, actividad derivada, confirmación del punto | No guarda RUT propio: el RUT vive en `organizacion.Persona` |
| `IntentoDuplicado` | Festividad, delegación del intento, RUT enmascarado, actor y fecha | Constancia del alta rechazada; no crea inscripción ni persona |

Reutiliza, sin duplicarlas: `organizacion.Delegacion` (solo delegaciones activas, RN-13), `organizacion.OrganizacionComunitaria` (la agrupación o JJ.VV.), `organizacion.Persona` (el menor, con RUT normalizado y único, RN-24), `actividades.Actividad` (la actividad derivada del punto confirmado) y `organizacion.RegistroAuditoria` (los cambios de estado).

## Reglas principales

- **Duplicado (RN-01, RN-15).** Un RUT no se inscribe dos veces en la misma festividad, aunque lo intente otra delegación: la unicidad `(festividad, persona)` está en la base y responde «RUT ya ingresado» sin revelar dónde está el registro. El intento rechazado deja un `IntentoDuplicado` con el RUT enmascarado. El mismo RUT sí puede inscribirse en otra festividad.
- **Ventana (RN-08).** La ventana y la festividad activa condicionan solo la creación. Asignar, validar y entregar ocurren cerca o después del evento y no se bloquean por el cierre.
- **Cupo (RN-11).** Puede fijarse por festividad, por delegación o en ambos niveles; se bloquea el que se agote primero y se informa cuál. El conteo y el bloqueo ocurren en la misma transacción del alta.
- **Catálogos (RN-03, RN-04, RN-05).** Rango de edad, tramo RSH y teléfono se validan contra el catálogo y sus reglas. Al editar solo se revalida lo que la edición cambia (T3c), porque un catálogo puede retirarse después del evento sin invalidar el registro histórico.
- **Estados y entrega (RN-12, RN-23).** `inscrita` → `validada` → `entregada`; `anulada` se alcanza desde `inscrita` o `validada`. `entregada` y `anulada` son finales. La entrega es una marca con fecha y responsable, sin archivos, y todo cambio de estado queda auditado con usuario y fecha/hora. No queda rastro de datos del menor en la auditoría.
- **Puntaje (RN-14, RN-20, RN-22).** Sin confirmación del Delegado no hay aporte. La confirmación deriva una `Actividad` con `origen='beneficio'` a nombre del Funcionario asignado —aunque otro registre la entrega— y el vínculo `actividad_derivada` impide que el mismo beneficio aporte dos veces. La actividad derivada no consume cupo diario y no entra al Tubo.
- **Reportes (REQ-12).** Inscritos, validados, entregados, pendientes y anuladas de una festividad, por delegación, agrupación, rango de edad y género, más los intentos de duplicado rechazados. Las cifras se calculan con una consulta agregada por desglose y coinciden con el listado; no exponen RUT, folio RSH, teléfono ni nombre del menor.

## Permisos por rol

| Rol | Alcance | Operaciones |
| --- | --- | --- |
| Funcionario | Solo las inscripciones que le asignaron | No crea inscripciones (rechazo también por URL directa). Valida y registra la entrega de las suyas; consulta solo las propias |
| Delegado | Su delegación | Crea, asigna a un Funcionario de su delegación, valida, entrega, anula y confirma el punto. Ve su reporte y no el de otra delegación |
| Coordinador | Todo el proceso | Crea y consulta; ve el reporte global y puede acotarlo a una delegación |
| Administrador | Todo el proceso | Lo mismo que Coordinación; ve además los intentos de duplicado rechazados, desglosados por delegación |

El RUT completo solo lo ven Administración, el Delegado de la delegación del registro y quien lo inscribió; los demás ven el RUT enmascarado. El listado muestra siempre el RUT enmascarado y no expone el folio RSH. El reporte no expone datos personales a ningún rol.

## Retención de datos

El folio RSH, el teléfono y el correo se conservan **doce meses** después del cierre de inscripción de la festividad. Cumplido el plazo se eliminan y quedan los agregados.

| Aspecto | Comportamiento |
| --- | --- |
| Plazo | `BENEFICIOS_RETENCION_MESES` en `config/settings.py`, configurable por esa variable de entorno. Por defecto `12`. Se lee en un solo lugar: `beneficios.retencion.plazo_meses` |
| Criterio de vencimiento | `cierre_inscripcion + plazo` en meses calendario, calculado con la fecha local (`timezone.localdate`), no con la del evento. Cumplida esa fecha los datos se eliminan; el día anterior todavía están disponibles |
| Qué se elimina | Folio RSH, teléfono y correo de la inscripción: quedan vacíos |
| Qué se conserva | Festividad, delegación, estado, rango de edad, tramo RSH, género, agrupación, código, actor y fecha del alta, asignación, entrega, actividad derivada y confirmación del punto. Por eso los agregados del reporte se siguen calculando igual |
| Vínculo del menor | La inscripción deja de apuntar a la persona original y apunta a una persona anonimizada, **marcada como preservada y sin RUT**. Es propia de cada registro, porque la unicidad `(festividad, persona)` impediría compartir una sola entre varias inscripciones de la misma festividad |
| Maestro de personas | No se modifica. El RUT vive en `organizacion.Persona`, compartido con las organizaciones: la persona original conserva nombre, RUT y contactos. La limpieza no lo borra (L50) |
| Idempotencia | Un registro ya vinculado a una persona preservada sin RUT no se vuelve a limpiar ni se cuenta otra vez: esa marca es la constancia de la limpieza |

**No hay excepción por reclamo** (decisión del equipo, L46). Todo registro vencido se limpia, aunque exista un reclamo abierto. Consecuencia asumida: un reclamo posterior al plazo queda sin respaldo en el sistema; la atención debe resolverse con la constancia que la persona usuaria conserve. Si el municipio necesita cubrir reclamos formales de largo plazo, se cambia el plazo en configuración —no en código— y se documenta la decisión.

La limpieza **no** crea, edita ni borra datos de `organizacion`: solo agrega la persona anonimizada y deja de referenciar a la original. No hay botón en pantalla; es una tarea de operación.

## Comandos disponibles

```bash
python manage.py purgar_beneficios            # limpia y cuenta los registros vencidos
python manage.py purgar_beneficios --dry-run  # solo cuenta, sin modificar nada
```

| Comando | Qué hace | Salida |
| --- | --- | --- |
| `purgar_beneficios` | Limpia los registros cuyo plazo venció. Todo ocurre en una sola transacción | `Registros vencidos limpiados: N.` |
| `purgar_beneficios --dry-run` | Informa cuántos registros se limpiarían, sin escribir | `Registros que se limpiarían: N. No se modificó ningún registro.` |

El conteo es el de los registros que efectivamente se limpian en esa ejecución, así que una segunda ejecución informa `0`. Con `BENEFICIOS_RETENCION_MESES` inválido (cero, negativo o no numérico) el comando se detiene con `CommandError` antes de escribir, porque un plazo en cero borraría los datos apenas se cierra la festividad. Es adecuado programarlo (cron o tarea diaria) sin `--dry-run`; conviene ejecutar `--dry-run` antes de un cambio de plazo.

## Límites conocidos

- **El maestro conserva el RUT.** Por diseño (L50) la limpieza no borra la persona original. Si el municipio exige eliminar también el RUT del maestro, hay que decidirlo con `organizacion`, porque ese registro se comparte con las organizaciones comunitarias.
- **Un registro anonimizado no se vuelve a guardar desde el formulario de edición**: folio, teléfono y correo vacíos ya no cumplen las exigencias del alta (REQ-04). Pasado el plazo el registro se consulta en agregados y en el detalle, no se edita. Es intencional.
- **Cada limpieza agrega una persona anonimizada al maestro** (una por registro), sin nombre real, sin RUT y sin contactos.
- **No hay marca de fecha de la limpieza.** La constancia es la persona preservada sin RUT. Si se necesita historial de cuándo se limpió cada registro, hay que agregar un campo y su migración.
- **Dos ejecuciones simultáneas** pueden crear dos personas anonimizadas para el mismo registro: la última escritura gana y queda una fila anonimizada sin uso. Ejecutar el comando desde una sola tarea programada.
- **`IntentoDuplicado` conserva el RUT enmascarado indefinidamente.** RN-16 no lo alcanza; si el municipio lo pide, es un cambio aparte.
- **Escrituras masivas** (`bulk_create`, `QuerySet.update` fuera de este módulo, `loaddata`) no pasan por `clean()` ni por el control de cupo.
- **Delegación desactivada.** El servicio y el modelo permiten entregar y confirmar, pero la pantalla responde 403 antes de llegar al modelo, porque `organizacion.actor_vigente` exige delegación activa (L32).
- **Datos del menor en pantallas.** El detalle muestra el RUT según la visibilidad escalonada y el folio RSH a quien tiene alcance; las capturas de evidencia del proyecto no deben incluir esos datos.
