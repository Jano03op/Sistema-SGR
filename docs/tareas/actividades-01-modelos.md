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
  - El alcance posterior a EVA 2 incluye Actividades y Evidencias en esta entrega; Agenda y puntuación siguen excluidas. Ver contrato activo en `docs/arquitectura.md`.
  - El Delegado cumple también la función de verificador (acordado en el equipo; no existe rol Verificador).

## Contrato y aceptación

- Datos, relaciones, permisos y rutas afectados:
  - FK a `cuentas.Usuario` (funcionario, validador, verificador) y a `indicadores.Item`.
  - Valida contra `indicadores.Periodo` (debe haber un período abierto que contenga la fecha).
  - Sin rutas en esta tarea.
- Dependencias de identidad y migraciones:
  - La migración de `actividades` depende de `cuentas` e `indicadores`.
  - Indicadores ya está en `main`, integrado en la rama de Actividades por `72842aa`; se conservan sus restricciones de catálogos inactivos. El cherry-pick `845e3cb` es antecedente histórico, no un paso a repetir.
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
- Verificación integrada (2026-10-17): `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe manage.py test actividades --verbosity 1` → 74 pruebas OK, 56,121 s, salida 0. SQLite efímero; no modifica la base del equipo.
- Verificación independiente completada (2026-10-17): copia aislada migrada solo con Actividades 0001/0002; ocho tablas preexistentes y ocho usuarios preservados, hash original intacto. Carrera SQLite con dos conexiones de archivo, repetida dos veces: una decisión aceptada, un `ValidationError` y una fila de historial. No acredita multiproceso general, navegador, MySQL ni producción.
- Regresión HTTP persistida: `actividades.tests.test_integracion`, 1 prueba OK (3,288 s, salida 0), con memoria y CSRF real; comando exacto en [plan](../plan-pruebas.md). No requiere RED nuevo: fija comportamiento ya verificado sin cambios de producto.
- Suite global histórica en `30cb096`: 344 pruebas OK (82,990 s, salida 0). Suite final tras la regresión: `DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 .venv/Scripts/python.exe manage.py test --verbosity 1` → 345 pruebas OK (84,500 s, salida 0), apta para integración local en `main`, sin push.

## Entrega

- Archivos afectados y límite de reversión:
  - Elimina `actividades/tests.py` (se reemplaza por el paquete `actividades/tests/`).
  - Modifica `actividades/models.py` y agrega `actividades/validadores.py` y `actividades/migrations/0001_initial.py`.
  - Requiere `Pillow` en `requirements.txt` (archivo compartido: avisar al equipo).
- Documentación activa: `docs/arquitectura.md` describe Actividad, Evidencia y Validacion; no actualizar snapshots históricos como contrato vigente.
- Referencia de revisión o commit (completa la sesión principal): —
