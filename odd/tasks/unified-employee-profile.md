# Shared employee profile
Base: refactor/coordinator-views, 26190b0. Preserve unfinished local Coordinator polish.
Scope: shared profile presentation and Delegate shortcuts; no new endpoints or permission changes.

## Specs

### S1
> ### 1. Reutilización de template y contexto por rol
> - Unifica la ficha del funcionario de **Delegado** y **Coordinador** sobre un mismo template base, adaptando solo el contexto del rol:
>   - **Breadcrumb:** `← Mi delegación` (o `← Funcionarios`) para Delegado; `← Delegaciones / <Nombre Delegación>` para Coordinador.
>   - **Sidebar activo:** `Funcionarios` para Delegado; `Delegaciones` para Coordinador.

### S2
> ### 2. Encabezado compacto + Barra de navegación del funcionario
> - **Encabezado (1 fila):**
>   - Izquierda: avatar con iniciales, nombre completo del funcionario, badge de **Cargo en pauta** y badge de **Delegación**.
>   - Derecha: selector de **`Período`** inline con recarga automática al cambiar (elimina la tarjeta extra de `Período` y el botón `Consultar`) + rango de fechas del período debajo.
> - **Botones de navegación (conservar y limpiar):**
>   - Mantén los 4 accesos directos del funcionario (**`Metas`**, **`Felicitaciones y reclamos`**, **`Actividades`**, **`Compromisos`**) justo debajo del encabezado como una barra compacta de pestañas/botones en línea (sin caja contenedora pesada), pasando el `período` activo en la URL de cada enlace y marcando el activo cuando corresponda.

### S3
> ### 3. Cuerpo unificado (igual a la nueva ficha)
> - **Bloque superior (2 columnas equilibradas):**
>   - **Izquierda — Cumplimiento del período:** Resultado individual final (0–120%) con semáforo oficial de SGR (`< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` barra llena en esmeralda + badge `+X% extra`), `Base de metas` y `Cumplimiento del cargo`.
>   - **Derecha — KPIs operativos del período (grilla 2×2):** `Aprobadas`, `En revisión`, `Rechazadas` y `Sin evidencia`, más el total de actividades registradas al pie. **Regla de color en ceros:** renderiza `0` en color neutro/atenuado (`var(--text-muted)`) —no en rojo para `Rechazadas: 0`— y aplica color semántico solo cuando el conteo sea `> 0`.
> - **Tabla `Ítems y metas del período`:**
>   - Columnas: `Ítem`, `Ponderador`, `Meta` (con subtexto si fue ajustada por ausencias), `Avance validado`, `Falta` y `Cumplimiento` (barra con semáforo 0–120% + `%` y fracción).
>   - **Alineación corregida:** alinea a la derecha tanto los encabezados (`th`) como las celdas (`td`) de las columnas numéricas (`PONDERADOR`, `META`, `AVANCE VALIDADO`, `FALTA`) para evitar que los números queden pegados entre columnas.
> - **Bloque inferior (grilla de 2 columnas):**
>   - **Izquierda — Ausencias del período:** días hábiles registrados, badge (`Ajuste proporcional aplicado` / `Sin ajuste en metas`) y listado o estado vacío limpio.
>   - **Derecha — Felicitaciones y reclamos:** `Base propia`, `Felicitaciones (N × +10 pts)` y `Reclamos (N × -30 pts)` mostrando el valor derecho con unidad en puntos (ej. `0 pts`, `+10 pts`, `-30 pts`), `Resultado individual (0–120%)`, ajuste neto, últimos registros y el enlace `Gestionar felicitaciones y reclamos →`.

### S4
> ### 4. Consistencia visual
> - Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

### S5
> Actualiza la ficha del funcionario del rol **Delegado** para que utilice el mismo diseño moderno y unificado que la nueva **Ficha resumen del funcionario** del rol Coordinador (compartiendo el mismo template o partial base para evitar duplicidad), conservando los **botones de navegación rápida del funcionario** y sin romper endpoints ni permisos.

## Tasks
- T1 [S1,S2,S3,S5] extend shared read context and adapt existing Delegate view without changing guards; public permission and parity tests — worker + parent — 02048d4 (done); Risk: items 2 and 3 (shared reads/personal data)
- T2 [S1–S5] shared template presentation and shortcuts, role wrappers, styling, and regression tests — worker + parent — 032065a and 4306315 (done)
- T3 [S1,S2,S4,S5] active sidebar, checks, independent verifier and local browser — parent — 032065a and 4306315 (done); Risk: item 3 (shared navigation)

## Log

### L1
Actualiza la ficha del funcionario del rol **Delegado** para que utilice el mismo diseño moderno y unificado que la nueva **Ficha resumen del funcionario** del rol Coordinador (compartiendo el mismo template o partial base para evitar duplicidad), conservando los **botones de navegación rápida del funcionario** y sin romper endpoints ni permisos.

### 1. Reutilización de template y contexto por rol
- Unifica la ficha del funcionario de **Delegado** y **Coordinador** sobre un mismo template base, adaptando solo el contexto del rol:
  - **Breadcrumb:** `← Mi delegación` (o `← Funcionarios`) para Delegado; `← Delegaciones / <Nombre Delegación>` para Coordinador.
  - **Sidebar activo:** `Funcionarios` para Delegado; `Delegaciones` para Coordinador.

### 2. Encabezado compacto + Barra de navegación del funcionario
- **Encabezado (1 fila):**
  - Izquierda: avatar con iniciales, nombre completo del funcionario, badge de **Cargo en pauta** y badge de **Delegación**.
  - Derecha: selector de **`Período`** inline con recarga automática al cambiar (elimina la tarjeta extra de `Período` y el botón `Consultar`) + rango de fechas del período debajo.
- **Botones de navegación (conservar y limpiar):**
  - Mantén los 4 accesos directos del funcionario (**`Metas`**, **`Felicitaciones y reclamos`**, **`Actividades`**, **`Compromisos`**) justo debajo del encabezado como una barra compacta de pestañas/botones en línea (sin caja contenedora pesada), pasando el `período` activo en la URL de cada enlace y marcando el activo cuando corresponda.

### 3. Cuerpo unificado (igual a la nueva ficha)
- **Bloque superior (2 columnas equilibradas):**
  - **Izquierda — Cumplimiento del período:** Resultado individual final (0–120%) con semáforo oficial de SGR (`< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` barra llena en esmeralda + badge `+X% extra`), `Base de metas` y `Cumplimiento del cargo`.
  - **Derecha — KPIs operativos del período (grilla 2×2):** `Aprobadas`, `En revisión`, `Rechazadas` y `Sin evidencia`, más el total de actividades registradas al pie. **Regla de color en ceros:** renderiza `0` en color neutro/atenuado (`var(--text-muted)`) —no en rojo para `Rechazadas: 0`— y aplica color semántico solo cuando el conteo sea `> 0`.
- **Tabla `Ítems y metas del período`:**
  - Columnas: `Ítem`, `Ponderador`, `Meta` (con subtexto si fue ajustada por ausencias), `Avance validado`, `Falta` y `Cumplimiento` (barra con semáforo 0–120% + `%` y fracción).
  - **Alineación corregida:** alinea a la derecha tanto los encabezados (`th`) como las celdas (`td`) de las columnas numéricas (`PONDERADOR`, `META`, `AVANCE VALIDADO`, `FALTA`) para evitar que los números queden pegados entre columnas.
- **Bloque inferior (grilla de 2 columnas):**
  - **Izquierda — Ausencias del período:** días hábiles registrados, badge (`Ajuste proporcional aplicado` / `Sin ajuste en metas`) y listado o estado vacío limpio.
  - **Derecha — Felicitaciones y reclamos:** `Base propia`, `Felicitaciones (N × +10 pts)` y `Reclamos (N × -30 pts)` mostrando el valor derecho con unidad en puntos (ej. `0 pts`, `+10 pts`, `-30 pts`), `Resultado individual (0–120%)`, ajuste neto, últimos registros y el enlace `Gestionar felicitaciones y reclamos →`.

### 4. Consistencia visual
- Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

### L2
Baseline browser verified the Delegate's old period card with Consultar, four original destinations, no active sidebar item, and missing period on Actividades. Kept route names, guards and legacy context; shared read service checks Delegate-only detail visibility before querying private lists. A Delegate whose delegation is inactive keeps the original aggregate profile but does not receive the new absence/recognition details; the Coordinator stays scoped as before. Both templates extend the same body, with role breadcrumb and four Delegate-only shortcuts. The zero KPI uses SGR muted tokens and the four numeric th/td use right alignment. Recognition row points use existing point constants. Browser exercised both roles and automatic closed period (all four links kept `periodo=2`; the Actividades URL returned Historial de validaciones), both themes with actual muted colors, right alignment (four headers and four cells), and no horizontal document overflow at 466 CSS px. A screenshot caught multiline Django inline comments leaking before DOCTYPE, switching to quirks mode; RED for both roles, removed the comments, and verified HTML standards mode in the browser. Final 66 tests passed in worktree and clean archive, and independent reviewer ran 59 before the template-comment fix. The broader 135-test check had exactly the two existing Dashboard failures in `agenda.tests.test_reconocimientos_integracion` (techo and traslado); baseline comparison confirmed the same names and sites. The differing comments were covered by the new focused regression. Five normalized responses on unrelated endpoints matched the baseline, including Activities with the supplied period. Slice boundaries: 02048d4 (shared context/security and tests), 032065a (shared presentation/navigation and tests; kept unified despite the larger review slice), 4306315 (standards-mode regression). Earlier unstaged Coordinator polish was not included. Preview 127.0.0.1:8020 uses its own demo clone. No push, merge or deployment.
