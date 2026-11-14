# R7: puntaje individual, respaldo y alertas

Implementación local del requerimiento revisado: el Delegado asigna felicitaciones y reclamos a un funcionario de su delegación. Se conserva la base compartida del cargo y se muestra, por separado, el resultado individual limitado a 0–120. No se migró la base activa ni se publicó o desplegó esta entrega.

## Reglas verificadas

| Regla | Resultado observado |
| --- | --- |
| Felicitación con respaldo formal y procedencia | PDF cargado desde el formulario real; base 80 → resultado individual 90. PDF/JPG/PNG y límite de 5 MB cubiertos por pruebas HTTP. |
| Reclamos por mala atención | Primer reclamo: 90 → 60; segundo: 60 → 30. Sin archivos ni nuevas actividades/cupos. |
| Aislamiento individual | Compañero del mismo cargo conserva base y resultado 80. |
| Alerta al Delegado | Dos reclamos en el trimestre muestran un aviso para informar a RRHH. Recurrencia en segundo trimestre consecutivo, incluido Q4→Q1, cubierta por pruebas. No se envían correos. |
| Metas de referencia | Delegado fija meta 3 y máximo 0; página muestra 1 de 3 y 2 de 0, sin cambiar el resultado 30. Cero no equivale a ausencia de meta. |
| Histórico | Registros anteriores sin funcionario se conservan informativos y sin puntaje. La migración aditiva se probó en base aislada. |
| Consulta y respaldo privado | Funcionario: consulta local, alta 403, detalle ajeno 404, respaldo autorizado 200, URL pública `/media/` 404. Administrador/Coordinador: consulta global y alta 403. |

## Pruebas y límites de evidencia

- Suite inicial del padre: **1.075 pruebas aprobadas**, `check` sin incidencias y sin deriva de migraciones.
- Verificación independiente: 94 pruebas y un probe HTTP de JPEG privado aprobados; una finalización acotada de controles inicialmente omitidos aprobó otras 38 pruebas y revisó la configuración Nginx local, que rechaza `/media/`. Veredicto S1–S10 cumplidos. No se exigió ni se verificó el servidor de producción.
- El navegador detectó un defecto adicional: el campo de archivo vacío de un reclamo multipart se recibía como `respaldo=''` en POST y era rechazado por la lista de campos permitidos. RED: dos fallos entre tres regresiones; corrección mínima: solo admitir ese campo de transporte cuando todos sus valores están vacíos, conservando el rechazo de texto falsificado y campos desconocidos. GREEN: 48 pruebas focalizadas y validación independiente dirigida de las tres regresiones.
- Suite completa posterior a la corrección: **1.078 pruebas aprobadas**, salida 0; `check` sin incidencias y `makemigrations --check --dry-run` sin cambios. El job final terminó tras 5 min 32 s.
- Diferencial único contra `34f9756`: rutas anteriores no afectadas y rechazos conservaron resultados; solo cambiaron las presentaciones individuales solicitadas. El guion fijó la fecha ficticia de una solicitud y normalizó el token CSRF aleatorio; no eliminó diferencias funcionales.
- Limitación de proceso: el RED inicial de T1 mostró API/modelo ausentes, no un RED conductual separado por cada regla. No se presenta como evidencia histórica más completa de la que existe.

## Navegador aislado

Ego Lite, espacio 3, aplicación en `127.0.0.1:8893`, SQLite en memoria y cuentas ficticias. Se recorrieron sesiones reales con CSRF de Delegado, Funcionario, compañero, Administrador y Coordinador. El primer intento de espera tras el login usó una URL incorrecta; se comprobó la redirección real a `/cuentas/inicio/` sin cambiar la aplicación.

Se inspeccionaron capturas locales: perfil móvil a 390 px (ancho de documento 390) y detalle de ajuste en escritorio. En consulta global, documento y viewport medían 1440 px. No es una auditoría visual exhaustiva. Las capturas y los auxiliares permanecen ignorados bajo `.venv/r7-browser/`; no contienen usuarios reales. El espacio terminó y el servidor efímero fue detenido.

## Entrega

Motor puro: `438b9eb`. Integración, migración `organizacion.0010_felicitacion_reclamo_funcionario_metas`, pruebas y documentación: `f3bb701`, sobre el motor puro. La evaluación nativa de ese rango devolvió riesgo medio y `reviewDue=false` (`under_budget`); la elevación por seguridad mantuvo la verificación independiente, ya satisfecha. No se inició revisión nativa ni se afirma aprobación o consumo de autoridad nativa. El seguimiento conserva commit, evaluación nativa y estado de cierre: [tareas de R7](../../../odd/tasks/felicitaciones-reclamos-puntaje.md). La activación en cualquier base existente requiere respaldo y autorización separada.
