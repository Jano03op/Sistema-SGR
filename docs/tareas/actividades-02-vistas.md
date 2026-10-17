# Tarea: Vistas, URLs y plantillas de Actividades

## Responsable y alcance

- Responsable: Matias Codoceo — app `actividades`.
- Incluye (todas con permiso validado en el servidor):
  - `mis_actividades` (Funcionario): lista solo las propias, con estado y motivo de rechazo.
  - `registrar` (Funcionario): crea Actividad y Evidencia en una sola transacción.
  - `corregir` (Funcionario dueño): reenvía una foto cuando la evidencia fue rechazada.
  - `cola_validacion` (Delegado): evidencias pendientes de su delegación.
  - `validar` (Delegado): aprobar o rechazar con motivo.
  - `historial_validaciones` (Delegado): decisiones de su delegación.
  - `archivo_evidencia` (dueño o Delegado de la delegación): entrega la foto solo a quien corresponde.
- No incluye: edición de los datos de una actividad rechazada, agenda colectiva, cálculo de cumplimiento ni semáforo. El cierre conecta solo los cuatro enlaces operativos del menú.

## Contrato y aceptación

- Rutas (espacio de nombres `actividades`): `mis/`, `nueva/`, `evidencia/<pk>/corregir/`, `evidencia/<pk>/archivo/`, `validacion/`, `validacion/<pk>/`, `historial/`.
- Reglas de respuesta:
  - Anónimo: redirige al acceso.
  - Rol que no corresponde: 403.
  - Objeto fuera del alcance del usuario: 404 (no revela que existe).
  - Acción desconocida: 400. Evidencia ya resuelta: 409.
  - Escrituras exigen CSRF.
- La foto no se publica con `MEDIA_URL`: se entrega por una vista con permiso, para evitar exposición directa de cargas.
- Archivos compartidos que requieren aviso y revisión:
  - `config/urls.py`: incluir `actividades.urls`.
  - `config/settings.py`: definir `MEDIA_ROOT`.
  - `requirements.txt`: agregar `Pillow`.
  - Menús de Funcionario y Delegado: conectados registro/lista propia y validación/historial respectivamente. Agenda y demás destinos pendientes conservan `#`; Mi cuenta y salida POST permanecen intactos.

### Supuestos a confirmar

1. "Pedir corrección" de la maqueta se reemplaza por Rechazar con motivo (ya acordado en la tarea 1).
2. Coordinador y Administrador no ven fotos de evidencias ni validan; no se amplían permisos por esta integración.
3. Corregir reenvía solo la foto; no permite editar los textos de la actividad.

## Evidencia

- Pruebas HTTP: `actividades/tests/test_vistas.py`; navegación pública: `actividades/tests/test_navegacion.py` (4 métodos).
- Comando y resultado RED: `python manage.py test actividades.tests.test_vistas` → fallan por rutas inexistentes.
- Navegación (2026-10-17): `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe manage.py test actividades.tests.test_navegacion --verbosity 1` → RED: 4 fallos de subcasos por destinos `#`, salida 1; GREEN: 4 pruebas OK, salida 0. Incluye preservación de Mi cuenta y salida POST/CSRF para ambos roles.
- Suite integrada con el mismo entorno: `.venv/Scripts/python.exe manage.py test actividades --verbosity 1` → 74 pruebas OK, 56,121 s, salida 0. Ver límites en `docs/plan-pruebas.md`.
- Indicadores ya está integrado desde `main` (`72842aa`); no bloquea la entrega. Verificación independiente completada (2026-10-17): flujo CSRF, fotos exactas, permisos, rechazo/corrección/aprobación e historial; migraciones 0001/0002 sobre copia aislada, ocho tablas y ocho usuarios preservados y hash original intacto.
- Regresión persistida: `actividades/tests/test_integracion.py`, 1 prueba OK (3,288 s, salida 0), con usuarios sintéticos, imágenes multipart e instantáneas completas ante rechazos. Sin RED nuevo ni cambios de producto; comando exacto y límites en [plan](../plan-pruebas.md).
- Suite global de `30cb096`: 344 pruebas OK (82,990 s, salida 0), evidencia histórica anterior a la regresión. Suite anterior a R3-001: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → 345 pruebas OK (84,500 s, salida 0). Revisión visual, MySQL y producción no acreditados; la evaluación inicial indicó `reviewDue=false`, pero la revisión explícita posterior encontró el bloqueo descrito abajo.

### Corrección acotada R3-001

- Hallazgo nativo: una instancia rechazada obsoleta podía reemplazar una foto ya corregida o aprobada. La corrección ahora reclama condicionalmente el estado rechazado persistido, dentro de una transacción y antes de guardar el archivo; un conflicto HTTP posterior al acceso autorizado devuelve 409. Se conservan propiedad, validación de archivo e historial.
- Regresión RED: 2 pruebas, 3 fallos (pendiente, aprobada y respuesta HTTP 302 en vez de 409). GREEN: 10 pruebas de decisiones/corrección HTTP y 3 de corrección previa; suite Activities: 78 pruebas OK. Se comprueban campos completos, historial y archivos sin cambios ante correcciones obsoletas. Verificación independiente focal: 13 pruebas OK; diferencial contra `3a04bd7` con salida, stdout y stderr idénticos para correcciones válidas y rechazos previos. Suite global posterior: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → 348 pruebas OK (97,130 s, salida 0). Comprobación parental: las 2 regresiones del hallazgo pasan; sin migraciones nuevas. Validador nativo pendiente: no se atribuye aprobación ni nuevo cierre en main.

## Entrega

- Archivos afectados: `actividades/{views,urls,formularios,permisos}.py`, 6 plantillas en `templates/actividades/` y los archivos compartidos indicados arriba.
- Documentación: agregar las rutas a `docs/` según corresponda.
