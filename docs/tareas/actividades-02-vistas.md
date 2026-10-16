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
- No incluye: edición de los datos de una actividad rechazada, agenda colectiva, enlaces del menú, cálculo de cumplimiento ni semáforo.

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
  - Menú (`templates/includes/nav_*.html`): conectar enlaces (paso final, opcional).

### Supuestos a confirmar

1. "Pedir corrección" de la maqueta se reemplaza por Rechazar con motivo (ya acordado en la tarea 1).
2. Coordinador y Administrador no ven fotos de evidencias (alcance no definido en `docs/roles-permisos.md`).
3. Corregir reenvía solo la foto; no permite editar los textos de la actividad.

## Evidencia

- Pruebas: `actividades/tests/test_vistas.py` (25 casos).
- Comando y resultado RED: `python manage.py test actividades.tests.test_vistas` → fallan por rutas inexistentes.
- Comando y resultado final, código de salida: (completar al terminar).
- Bloqueos y pendientes: merge de `indicadores` a `main`.

## Entrega

- Archivos afectados: `actividades/{views,urls,formularios,permisos}.py`, 6 plantillas en `templates/actividades/` y los archivos compartidos indicados arriba.
- Documentación: agregar las rutas a `docs/` según corresponda.
