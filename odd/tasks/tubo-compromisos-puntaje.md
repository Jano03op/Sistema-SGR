# Tubo: scoring decisions for commitments

Base: refactor/coordinator-views, 4c84876. Additive only: no endpoint, scope or scoring rule changes.

## Specs

### S1
> finalmente añade datos al tubo para ver los dashboards compromisos aprobados y rechazados con puntos y sin puntos

### S2
> El usuario eligió **Decisión de puntaje** en la aclaración: los compromisos realizados se clasifican por la decisión explícita de puntaje (`puntuar`): aprobados **con puntos** (`puntuar=True` sin confirmación histórica pendiente), **sin puntos / rechazados** (`puntuar=False`), **por decidir** (`puntuar=None` o confirmación histórica pendiente) y **a corregir** cuando existe corrección activa, que conserva su precedencia. No se usa el estado de la foto/evidencia como sustituto de la decisión de puntaje. Los compromisos pendientes de realización no se mezclan con los realizados.

## Tasks
- T1 [S1,S2] shared canonical commitment scoring-decision counts, aggregate in Tubo context for each role/filter/period, no-write and permission/regression tests — worker + parent — pending commit (9 focused tests green); Risk: item 2 (aggregates scoped by role) and item 3 (reused dashboard/selector)
- T2 [S1,S2] present compact decision dashboard in Tubo with accessible labels/colors; public HTTP tests and browser check — worker + parent — pending commit
- T3 [S1,S2] integrated verification, independent review if needed and task log — parent — pending

## Log

### L1
finalmente añade datos al tubo para ver los dashboards compromisos aprobados y rechazados con puntos y sin puntos

### L2 (clarification)
Pregunta: «En El Tubo, ¿qué deben representar «aprobados» y «rechazados» en el desglose con puntos y sin puntos?». El usuario eligió: **Decisión de puntaje** — «Compromisos realizados: aprobados con/sin puntos según la decisión de puntaje y rechazados sin puntos. Mantiene pendientes aparte.»

### L3
T1/T2 implemented canonical `agenda/decisiones_compromisos.py`: realized commitments (`estado=REALIZADO`, `actividad_id` non-null, deadline inside selected period), scope/filter-limited Tubo base; same classification as Delegate analytical dashboard (puntuar True without historical pending = Aprobados con puntos; False = Rechazados sin puntos; None/historical pending = Por decidir; active correction precedence = A Corregir). Dashboard delegate `datos_decisiones` refactored to reuse classifier preserving its output, labels, order, espera and tests. `seguimiento.contexto['decisiones_puntaje']` additive aggregate with four categories, total, no writes, constant queries; panel displayed only in `seccion=tubo`, accessible neutral zeros, tokens dark/light. RED 1 failure+14 errors, GREEN 9 focused; regression 27 tests green (dashboard trends, tubo quick filters, decisions). Browser and independent verification pending.