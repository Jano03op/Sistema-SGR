# Tarea: Modelos de Actividad, Evidencia y Validacion con sus reglas de dominio

## Responsable y alcance

- Responsable: (tu nombre) — app `actividades`.
- Entidad o módulo: `actividades` (modelos, validadores, migración y pruebas).
- Incluye:
  - `Actividad`: funcionario, ítem, fecha, descripción, acción, contacto, teléfono, `ingresa_agenda`, código único e inmutable (`ACT-AAAA-NNNNNN`).
  - `Evidencia`: una por actividad; archivo de imagen, estado (pendiente, aprobada, rechazada), observación, validador y fecha de validación.
  - `Validacion`: historial que solo se agrega, con verificador, resultado, observación y fecha.
  - Reglas dentro de las clases: `Evidencia.aprobar()`, `rechazar()`, `corregir()`, `Actividad.puede_editar()` y `Actividad.aprobadas_de()`.
  - Validadores de archivo (JPG/PNG/WEBP, máximo 5 MB) y de teléfono.
- No incluye: vistas, URLs, plantillas, agenda, cálculo de cumplimiento ni semáforo (tareas siguientes). Tampoco edita nada de `cuentas`, `organizacion` ni `indicadores`.
- Validación del profesor o acuerdo pendiente:
  - `docs/roles-permisos.md` marca Actividades y Evidencias como diferidas más allá de EVA 2: confirmar alcance.
  - El Delegado cumple también la función de verificador (acordado en el equipo; no existe rol Verificador).

## Contrato y aceptación

- Datos, relaciones, permisos y rutas afectados:
  - FK a `cuentas.Usuario` (funcionario, validador, verificador) y a `indicadores.Item`.
  - Valida contra `indicadores.Periodo` (debe haber un período abierto que contenga la fecha).
  - Sin rutas en esta tarea.
- Dependencias de identidad y migraciones:
  - La migración de `actividades` depende de `cuentas` e `indicadores`.
  - `indicadores` aún no está en `main`: se trajo temporalmente con `git cherry-pick 845e3cb`. Antes de abrir el PR, esperar el merge de esa rama o avisar al equipo.
- [x] Comportamiento verificable definido.
- [x] Reglas y casos inválidos definidos.
- [ ] Revisor de archivos compartidos identificado (la tarea siguiente necesitará `MEDIA_ROOT` y `urls.py` raíz).

### Supuestos a confirmar

1. El funcionario puede editar su actividad si no tiene evidencia o si esta fue rechazada; no si está pendiente ni aprobada.
2. Rechazar con motivo cumple la función de "solicitar corrección"; no hay cuarto estado.
3. Solo el Delegado activo de la misma delegación y distinto del autor valida; Coordinador y Administrador no validan. Cambiar de rol no habilita autovalidación.
4. Aprobar y rechazar registran `validada_en`; solo una decisión puede cambiar cada estado pendiente y agregar su registro de historial, incluso con instancias desactualizadas o solicitudes simultáneas.
5. Formato de teléfono: `+` opcional y entre 8 y 15 dígitos o espacios.

## Evidencia

- Pruebas unitarias de reglas previstas: `actividades/tests/test_validadores.py`.
- Regresiones de decisiones: `actividades/tests/test_decisiones.py` cubre instancias desactualizadas, autovalidación tras cambio de rol y fecha de rechazo. Ejecutar con `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1` mediante `python manage.py test actividades.tests.test_decisiones`; nunca contra la base del equipo.
- Verificación de estas regresiones (2026-10-17): contra copia aislada de `9759907`, 3 pruebas con 7 fallos de subcasos (salida 1); con las correcciones locales, 3 pruebas pasan (salida 0). Esto prueba instancias obsoletas secuenciales; no equivale a una prueba de solicitudes concurrentes reales.
- Pruebas de integración HTTP/DB previstas: `test_actividad.py` y `test_evidencia.py` (ORM, sin HTTP en esta tarea).
- Comando y resultado RED: `python manage.py test actividades` → errores por modelos inexistentes.
- Comando y resultado final, código de salida: (completar al terminar).
- Bloqueos y pendientes: merge de `indicadores` a `main`.

## Entrega

- Archivos afectados y límite de reversión:
  - Elimina `actividades/tests.py` (se reemplaza por el paquete `actividades/tests/`).
  - Modifica `actividades/models.py` y agrega `actividades/validadores.py` y `actividades/migrations/0001_initial.py`.
  - Requiere `Pillow` en `requirements.txt` (archivo compartido: avisar al equipo).
- Documentación actualizada: agregar `Actividad`, `Evidencia` y `Validacion` a `docs/diccionario-datos.md`.
- Referencia de revisión o commit (completa la sesión principal): —
