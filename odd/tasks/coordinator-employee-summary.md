# Coordinator employee summary
Base: refactor/coordinator-views, aeba383; existing local polish remains untouched.
Only a read-only Coordinator summary and its navigation; legacy role endpoints keep their contracts.

## Specs

### S1
> ### 1. Investigación previa (antes de crear código nuevo)
> - Revisa a qué URL/vista apunta actualmente el enlace del nombre del funcionario en la tabla `Funcionarios activos` del **Detalle de delegación** del Coordinador.
> - Verifica qué vistas de ficha o cumplimiento individual ya existen en el sistema (por ejemplo, `agenda/perfil`, la vista que abre `Ver ficha oficial` desde el Dashboard del delegado o cualquier ficha en `cuentas/`).
> - **Reutiliza la misma fuente de datos y servicios de cálculo** de metas, ausencias y felicitaciones/reclamos que usa el sistema para evitar desfases numéricos. Si ya existe una ficha oficial adecuada, adáptala y habilita el acceso para el rol Coordinador; si no existe una vista unificada con estas secciones, créala en una ruta limpia (ej. `/delegaciones/<delegacion_id>/funcionarios/<funcionario_id>/` o reutilizando la ruta de ficha oficial) sin romper los endpoints actuales.

### S2
> ### 2. Navegación y encabezado
> - Actualiza el enlace en la tabla `Funcionarios activos` del **Detalle de delegación** para que apunte a esta **Ficha resumen del funcionario**, preservando el `período` activo en la URL.
> - Incluye un breadcrumb de retorno claro (`← Delegaciones / <Nombre Delegación>`) y mantén **`Delegaciones`** marcado como ítem activo en el menú lateral del Coordinador.
> - **Encabezado (1 fila):**
>   - Izquierda: avatar con iniciales, nombre completo del funcionario, badge de **Cargo en pauta** y nombre de la **Delegación**.
>   - Derecha: selector de **`Período`** inline con recarga automática al cambiar + rango de fechas del período.

### S3
> ### 3. Bloque resumen superior (2 columnas equilibradas)
> - **Columna izquierda — Cumplimiento del período:**
>   - Indicador principal (dona SVG o métrica destacada) con el **semáforo oficial de SGR (escala 0–120%)**: `< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` mantener la barra/arco al 100% en esmeralda con badge `+X% extra`.
>   - Muestra claramente **Resultado individual final** (0–120%), **Base de metas** y referencia al **Cumplimiento del cargo**.
> - **Columna derecha — KPIs operativos del período (grilla 2×2):**
>   - `Aprobadas`, `En revisión` (en ámbar solo si > 0, neutro si es 0), `Rechazadas` y `Sin evidencia`, con el total de actividades registradas.

### S4
> ### 4. Sección "Ítems y metas del período"
> - Tabla limpia con la pauta asignada al funcionario en el período seleccionado:
>   - Columnas: `Ítem`, `Ponderador`, `Meta` (si hubo prorrateo por ausencias, muestra el subtexto sutil `Base: X · ajustada`), `Avance validado`, `Falta` (o `Completa` en verde si es 0) y `Cumplimiento` (barra de progreso con semáforo 0–120% + porcentaje).
>   - Si el funcionario no tiene metas asignadas en el período, muestra un estado vacío claro (recordando que no cuenta como 0%).

### S5
> ### 5. Sección "Ausencias" y "Felicitaciones y reclamos" (grilla de 2 columnas)
> - **Columna izquierda — Ausencias del período:**
>   - Total de días hábiles registrados en el período y badge de estado (`Ajuste proporcional aplicado` o `Sin ajuste en metas`).
>   - Listado compacto de ausencias del período (tipo, rango de fechas y días hábiles) o estado vacío limpio si no registra ausencias.
> - **Columna derecha — Felicitaciones y reclamos:**
>   - Desglose compacto: `Base propia`, `Felicitaciones (N × +10 pts)`, `Reclamos (N × -30 pts)`, `Resultado individual (0–120%)` y badge con el ajuste neto en puntos (`+10 pts`, `0 pts`, `-30 pts`).
>   - Listado breve de las felicitaciones y reclamos registrados en el período (fecha, tipo y motivo/resumen) o estado vacío limpio, más un enlace discreto `Gestionar felicitaciones y reclamos →` hacia la vista de gestión que antes se abría por defecto.

### S6
> ### 6. Permisos y consistencia visual
> - Asegura control de acceso correcto: el **Coordinador** puede consultar la ficha de cualquier funcionario de cualquier delegación (en modo lectura + enlaces a gestión si corresponde); el **Delegado** solo funcionarios de su propia delegación.
> - Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

## Tasks
- T1 [S1,S2,S3,S4,S5,S6] canonical read model and role-bound GET route, security/public tests — worker + parent — 4676829 (done); Risk: items 2 and 3 (role/person scope and shared absence calculation)
- T2 [S2,S3,S4,S5,S6] responsive summary template, tokens and period interaction, public UI checks — worker + parent — ec067d5, cfc2e59 (done)
- T3 [S2,S6] list and sidebar links, integration, independent verification and browser checks — parent — cfc2e59 (done); Risk: item 3 (shared navigation)

## Log

### L1
Al hacer clic en un funcionario desde la vista **Detalle de delegación** del rol Coordinador, actualmente redirige a la vista de felicitaciones del funcionario en lugar de mostrar su ficha resumen completa. Investiga las vistas existentes del sistema y corrige este flujo siguiendo estos pasos:

### 1. Investigación previa (antes de crear código nuevo)
- Revisa a qué URL/vista apunta actualmente el enlace del nombre del funcionario en la tabla `Funcionarios activos` del **Detalle de delegación** del Coordinador.
- Verifica qué vistas de ficha o cumplimiento individual ya existen en el sistema (por ejemplo, `agenda/perfil`, la vista que abre `Ver ficha oficial` desde el Dashboard del delegado o cualquier ficha en `cuentas/`).
- **Reutiliza la misma fuente de datos y servicios de cálculo** de metas, ausencias y felicitaciones/reclamos que usa el sistema para evitar desfases numéricos. Si ya existe una ficha oficial adecuada, adáptala y habilita el acceso para el rol Coordinador; si no existe una vista unificada con estas secciones, créala en una ruta limpia (ej. `/delegaciones/<delegacion_id>/funcionarios/<funcionario_id>/` o reutilizando la ruta de ficha oficial) sin romper los endpoints actuales.

### 2. Navegación y encabezado
- Actualiza el enlace en la tabla `Funcionarios activos` del **Detalle de delegación** para que apunte a esta **Ficha resumen del funcionario**, preservando el `período` activo en la URL.
- Incluye un breadcrumb de retorno claro (`← Delegaciones / <Nombre Delegación>`) y mantén **`Delegaciones`** marcado como ítem activo en el menú lateral del Coordinador.
- **Encabezado (1 fila):**
  - Izquierda: avatar con iniciales, nombre completo del funcionario, badge de **Cargo en pauta** y nombre de la **Delegación**.
  - Derecha: selector de **`Período`** inline con recarga automática al cambiar + rango de fechas del período.

### 3. Bloque resumen superior (2 columnas equilibradas)
- **Columna izquierda — Cumplimiento del período:**
  - Indicador principal (dona SVG o métrica destacada) con el **semáforo oficial de SGR (escala 0–120%)**: `< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` mantener la barra/arco al 100% en esmeralda con badge `+X% extra`.
  - Muestra claramente **Resultado individual final** (0–120%), **Base de metas** y referencia al **Cumplimiento del cargo**.
- **Columna derecha — KPIs operativos del período (grilla 2×2):**
  - `Aprobadas`, `En revisión` (en ámbar solo si > 0, neutro si es 0), `Rechazadas` y `Sin evidencia`, con el total de actividades registradas.

### 4. Sección "Ítems y metas del período"
- Tabla limpia con la pauta asignada al funcionario en el período seleccionado:
  - Columnas: `Ítem`, `Ponderador`, `Meta` (si hubo prorrateo por ausencias, muestra el subtexto sutil `Base: X · ajustada`), `Avance validado`, `Falta` (o `Completa` en verde si es 0) y `Cumplimiento` (barra de progreso con semáforo 0–120% + porcentaje).
  - Si el funcionario no tiene metas asignadas en el período, muestra un estado vacío claro (recordando que no cuenta como 0%).

### 5. Sección "Ausencias" y "Felicitaciones y reclamos" (grilla de 2 columnas)
- **Columna izquierda — Ausencias del período:**
  - Total de días hábiles registrados en el período y badge de estado (`Ajuste proporcional aplicado` o `Sin ajuste en metas`).
  - Listado compacto de ausencias del período (tipo, rango de fechas y días hábiles) o estado vacío limpio si no registra ausencias.
- **Columna derecha — Felicitaciones y reclamos:**
  - Desglose compacto: `Base propia`, `Felicitaciones (N × +10 pts)`, `Reclamos (N × -30 pts)`, `Resultado individual (0–120%)` y badge con el ajuste neto en puntos (`+10 pts`, `0 pts`, `-30 pts`).
  - Listado breve de las felicitaciones y reclamos registrados en el período (fecha, tipo y motivo/resumen) o estado vacío limpio, más un enlace discreto `Gestionar felicitaciones y reclamos →` hacia la vista de gestión que antes se abría por defecto.

### 6. Permisos y consistencia visual
- Asegura control de acceso correcto: el **Coordinador** puede consultar la ficha de cualquier funcionario de cualquier delegación (en modo lectura + enlaces a gestión si corresponde); el **Delegado** solo funcionarios de su propia delegación.
- Mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR y trato formal (*usted*) en todo el micro-copy.

### L2
Reproduced the old link in the browser: `/organizacion/felicitaciones-reclamos/?funcionario=…&periodo=…`. The self-service profile uses `selectores.perfil` for the signed-in person; `agenda:funcionario_detalle` uses it for a scoped Delegate, with separate management links. No Coordinator unified route existed. Created the nested GET-only Coordinator route, keeping the original Delegate path and permissions. The detail composes the canonical personal profile, personal assignments, group averages, weekday clipping, and visible recognitions. Historical records without formal backing remain listed, not counted, and do not expose documents. RED recorded for missing route, presentation and historical list; both initial fixture errors (reclamo backing, legacy unbacked model record) were corrected before the clean access RED. The final run passed 140 focused tests, and the independent verifier passed 34 tests in both its review and S5 follow-up. Archived cfc2e59 without prior local edits: 58 tests passed. Four normalized legacy HTTP responses (Delegate detail/home, employee self-profile, Administrator delegation detail) were unchanged against aeba383 with overlapping fixture absences. Browser: clicked names from Centro; selected open/closed periods, kept period in return links, inspected both themes and checked no page overflow at 466 CSS px; historical demo record marked “No puntúa”. Preview at 127.0.0.1:8019 with isolated demo copy. Earlier local Coordinator polish is excluded from all new commits. Slice boundaries: ec067d5 (309 lines presentation), 4676829 (483 added lines including security fixtures; over target to keep endpoint and tests together), cfc2e59 (navigation and UI regressions, 339 added lines). No push, merge or deployment.
