# Coordinator views
Base: main 7e9f291. Scope: Coordinator presentation; preserve endpoints and calculations.

## Specs

### S1
> ### 1. Tablero (`Resumen de las delegaciones`)
> - **Eliminar la duplicación interna (dos páginas pegadas en una):**
>   - Fusiona las dos filas de KPIs (superior e inferior) en **una sola franja compacta de 4–5 indicadores** (`Resultado global`, `Delegaciones / Funcionarios`, `Actividades registradas`, `Evidencias pendientes`, `Organizaciones vinculadas`), eliminando la repetición entre `Evidencias pendientes` y `Evidencias sin validar`.
>   - Elimina la tabla inferior duplicada **`Resultado por delegación`** (ya está cubierta por `Cumplimiento por delegación` arriba y por la vista `Delegaciones`).
> - **Limpiar encabezado y filtros:**
>   - Elimina el doble encabezado (`SEGUIMIENTO OPERATIVO / Panel de gestión`) y reemplaza el botón verde ambiguo `Ver detalle` por un botón secundario claro (`Ver delegaciones →`).
>   - Sube los filtros (`Período`, `Comparar con`, `Delegación`, `Categoría de organización`) a una barra compacta con recarga automática al cambiar, eliminando el botón `Aplicar` y la segunda fila de `Restablecer` (muestra `Limpiar` inline solo cuando haya filtros activos).
>   - Reemplaza los textos aclaratorios largos incrustados y los 3 enlaces repetitivos `▶ Ver datos como tabla` por un único botón **`? Metodología`** en el encabezado (que abra un modal limpio).
> - **Corregir el bug visual en `Cobertura comunitaria`:**
>   - Un valor de `0 con vínculo` **nunca debe renderizar una barra celeste al 50% de ancho**. Elimina el color celeste fuera de paleta; si no hay organizaciones vinculadas en el período, muestra un estado vacío compacto (*"Sin organizaciones vinculadas en el período"*) o una pista vacía con texto atenuado.
> - **Aplicar semáforo oficial (0–120%) en `Cumplimiento por delegación`:**
>   - `< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%`, barra llena al 100% en esmeralda + badge `+X% extra`.

### S2
> ### 2. Grilla `Delegaciones`
> - **Sincronizar sidebar activo:** marca **`Delegaciones`** como ítem activo en el menú lateral (actualmente deja marcado `Tablero`).
> - **Compactar encabezado:** sube `Período` y un único select combinado de orden (`Nombre A–Z`, `Mayor cumplimiento`, `Menor cumplimiento`, `Más actividades`) inline a la derecha del título, eliminando el select separado `Dirección`, el botón verde `Aplicar` y reemplazando `▶ Cómo se calcula` por **`? Metodología`**.
> - **Limpieza visual en tarjetas:**
>   - Corrige el bug de borde parcial/cortado en la mitad inferior de las tarjetas (como aparece en `Centro`) dejando un borde completo y consistente en hover/foco.
>   - Oculta la etiqueta redundante `Activa` en todas las tarjetas (muestra un badge neutro únicamente si una delegación está `Inactiva`).

### S3
> ### 3. Detalle de delegación (ej. `Centro`)
> - **Sincronizar sidebar y encabezado:** mantén **`Delegaciones`** activo en el sidebar y usa el mismo encabezado inline (`Período`, orden combinado y `? Metodología`).
> - **Corregir singular/plural:** en las tarjetas de `Cumplimiento por cargo`, corrige `1 funcionarios activos` por **`1 funcionario activo`** cuando el conteo sea 1.
> - **Hacer interactivo `Cumplimiento por cargo`:** al hacer clic en cualquier tarjeta de cargo (`Rural`, `AP ADM.`, etc.), destaca la tarjeta seleccionada y filtra la tabla `Funcionarios activos` de abajo por ese cargo, mostrando un botón/pill para volver a ver todos los cargos.
> - **Limpiar columna `Resultado individual` en la tabla:** muestra únicamente el porcentaje (`0%`, `45%`) cuando el ajuste sea `0 puntos`, y renderiza el subtexto `Base X% · ±Y pts` **solo cuando exista un ajuste distinto de 0**.

### S4
> ### 4. Consistencia transversal
> - Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

### S5
> Refactoriza y simplifica las 3 vistas del rol **Coordinador** (**Tablero / Resumen de las delegaciones**, **Delegaciones** y **Detalle de delegación**) para eliminar duplicaciones, corregir bugs visuales y unificar su lenguaje con el resto de SGR, sin alterar los endpoints ni la lógica de cálculo actual.

## Tasks
- T1 [S1,S4,S5] dashboard presentation and tests — worker + parent — fa7a9bd, d1f88f1 (done)
- T2 [S2,S3,S4,S5] delegation grid/detail, Coordinator navigation and tests — worker + parent — 3d5747c (done)
- T3 [S1–S5] integration, public and browser verification — parent + independent verifier — aa51450; partial (independent verifier unavailable)

## Log

### L1
Refactoriza y simplifica las 3 vistas del rol **Coordinador** (**Tablero / Resumen de las delegaciones**, **Delegaciones** y **Detalle de delegación**) para eliminar duplicaciones, corregir bugs visuales y unificar su lenguaje con el resto de SGR, sin alterar los endpoints ni la lógica de cálculo actual.

### 1. Tablero (`Resumen de las delegaciones`)
- **Eliminar la duplicación interna (dos páginas pegadas en una):**
  - Fusiona las dos filas de KPIs (superior e inferior) en **una sola franja compacta de 4–5 indicadores** (`Resultado global`, `Delegaciones / Funcionarios`, `Actividades registradas`, `Evidencias pendientes`, `Organizaciones vinculadas`), eliminando la repetición entre `Evidencias pendientes` y `Evidencias sin validar`.
  - Elimina la tabla inferior duplicada **`Resultado por delegación`** (ya está cubierta por `Cumplimiento por delegación` arriba y por la vista `Delegaciones`).
- **Limpiar encabezado y filtros:**
  - Elimina el doble encabezado (`SEGUIMIENTO OPERATIVO / Panel de gestión`) y reemplaza el botón verde ambiguo `Ver detalle` por un botón secundario claro (`Ver delegaciones →`).
  - Sube los filtros (`Período`, `Comparar con`, `Delegación`, `Categoría de organización`) a una barra compacta con recarga automática al cambiar, eliminando el botón `Aplicar` y la segunda fila de `Restablecer` (muestra `Limpiar` inline solo cuando haya filtros activos).
  - Reemplaza los textos aclaratorios largos incrustados y los 3 enlaces repetitivos `▶ Ver datos como tabla` por un único botón **`? Metodología`** en el encabezado (que abra un modal limpio).
- **Corregir el bug visual en `Cobertura comunitaria`:**
  - Un valor de `0 con vínculo` **nunca debe renderizar una barra celeste al 50% de ancho**. Elimina el color celeste fuera de paleta; si no hay organizaciones vinculadas en el período, muestra un estado vacío compacto (*"Sin organizaciones vinculadas en el período"*) o una pista vacía con texto atenuado.
- **Aplicar semáforo oficial (0–120%) en `Cumplimiento por delegación`:**
  - `< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%`, barra llena al 100% en esmeralda + badge `+X% extra`.

### 2. Grilla `Delegaciones`
- **Sincronizar sidebar activo:** marca **`Delegaciones`** como ítem activo en el menú lateral (actualmente deja marcado `Tablero`).
- **Compactar encabezado:** sube `Período` y un único select combinado de orden (`Nombre A–Z`, `Mayor cumplimiento`, `Menor cumplimiento`, `Más actividades`) inline a la derecha del título, eliminando el select separado `Dirección`, el botón verde `Aplicar` y reemplazando `▶ Cómo se calcula` por **`? Metodología`**.
- **Limpieza visual en tarjetas:**
  - Corrige el bug de borde parcial/cortado en la mitad inferior de las tarjetas (como aparece en `Centro`) dejando un borde completo y consistente en hover/foco.
  - Oculta la etiqueta redundante `Activa` en todas las tarjetas (muestra un badge neutro únicamente si una delegación está `Inactiva`).

### 3. Detalle de delegación (ej. `Centro`)
- **Sincronizar sidebar y encabezado:** mantén **`Delegaciones`** activo en el sidebar y usa el mismo encabezado inline (`Período`, orden combinado y `? Metodología`).
- **Corregir singular/plural:** en las tarjetas de `Cumplimiento por cargo`, corrige `1 funcionarios activos` por **`1 funcionario activo`** cuando el conteo sea 1.
- **Hacer interactivo `Cumplimiento por cargo`:** al hacer clic en cualquier tarjeta de cargo (`Rural`, `AP ADM.`, etc.), destaca la tarjeta seleccionada y filtra la tabla `Funcionarios activos` de abajo por ese cargo, mostrando un botón/pill para volver a ver todos los cargos.
- **Limpiar columna `Resultado individual` en la tabla:** muestra únicamente el porcentaje (`0%`, `45%`) cuando el ajuste sea `0 puntos`, y renderiza el subtexto `Base X% · ±Y pts` **solo cuando exista un ajuste distinto de 0**.

### 4. Consistencia transversal
- Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

### L2
T1 RED: duplicated heading, 1/33. GREEN: 66 tests; then 41 focused tests after moving the methodology trigger into the main heading and refining formal copy. Browser: native modal opened; exactly five KPIs; six empty states without linked bars, no duplicate table disclosures; selecting Centro issued the existing GET with the existing parameters. T1 commit fa7a9bd. Shared-template risk and whole-feature browser checks remain in T3.

### L3
T2 worker draft widened the sort vocabulary and changed shared admin presentation; parent reverted the server parser and legacy admin partial, scoped rendering/asset changes to Coordinator, and mapped the combined control to the original GET pair in the UI. The public ordering test retained every original ordering/validation assertion and now checks the hidden contract and selected combined option. RED (draft): 3 new failures plus 5 verified pre-existing; RED (reconciled): 1 obsolete control assertion; GREEN final: 85 focused tests and both JS syntax checks. Eight normalized HTTP responses and exit/stderr matched main for unrelated roles. Browser confirmed real auto-submit with original params, sidebar active, full 4-side border, native modal, 9 → 1 → 9 staff rows and reset focus. Dark/light tested on real demo pages. Commits 3d5747c (T2) and d1f88f1 (T1 polish). Slice boundaries: dashboard fa7a9bd, delegation views and their tests 3d5747c, dashboard comparison polish d1f88f1; delegation slice is larger than target because shared controls/navigation, behavior and public regressions travel together. Nothing published.

### L4
Final preview served from commit d1f88f1, isolated SQLite clone on localhost:8018. Browser rechecked the light theme at 466 CSS px: Tablero active, five KPIs, no linked bar in the empty state, accurate 100% cap in Metodología, and no page-level overflow. Independent Risk 3 verifier timed out without a verdict after receiving authorized probes. The final HTTP differential passed: eight normalized responses matched baseline, with matching process exit codes and stderr.

### L5
Full Django verification before the test-only fix: branch 2,324 tests, 38 failures, 1 error, 4 skipped; main 2,306 tests, 37 failures, 1 error, 4 skipped. Sorted failure/error identifiers matched except the Coordinator subtest of `test_todos_comparten_el_mismo_cumplimiento`, which looked for a removed KPI div, not a different value. The pre-existing error was the incremental organization migration test. Commit aa51450 retained the real 25% expectation and asserted it in the consolidated `Resultado global` KPI. Targeted rerun including that test and the full affected surface: 90 tests passed. Production files did not change after the full runs; those runs were not repeated after the test-only fix. Required independent verification did not produce a verdict; T3 remains partial. Nothing pushed, merged, or deployed.

### L6 (micro-adjustments)
Applied three follow-up Coordinator presentation adjustments: whole cargo card is a native filter button with reset above the employee table; zero linked network renders one card-level empty message; grid/detail headers align period/order/methodology and place the range in the subtitle. RED 3/3 then 91 focused tests passed; browser confirmed 9→1→9 cargo filtering, reset focus and both themes. Later worktree includes unrelated employee-profile commits; this micro-adjustment slice is committed separately.
