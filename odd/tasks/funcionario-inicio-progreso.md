# Employee home and progress
Base: refactor/coordinator-views, b54dba1; preserve unrelated pending local polish.
Endpoints keep their contracts/access; employee sees only own operational data.

## Specs

### S1
> ### 1. Vista "Inicio" (foco operativo del día a día)
> Reemplaza la repetición de la tabla de metas en `cuentas/inicio` por un tablero operativo liviano:
> - **Encabezado (1 fila):**
>   - Izquierda: título `Inicio` (o `Mi día`) + fecha actual y período activo en texto sutil.
>   - Derecha:
>     - Indicador compacto de **Cupo diario compartido** (elimina la tarjeta gigante de `Límite diario`): muestra `X de 7 disponibles hoy` + puntos visuales de uso + tooltip `i` (*"Límite diario compartido entre actividades y compromisos de El Tubo"*). Si llega a `0`, deshabilita ambos botones de ingreso con tooltip explicativo.
>     - Botón secundario **`+ Ingresar compromiso`** (hacia nuevo compromiso en El Tubo).
>     - Botón primario **`+ Registrar actividad`** en verde esmeralda sobrio.
> - **KPIs de acción (grilla de 4 tarjetas clickeables):**
>   - Elimina la tarjeta duplicada de `Semáforo de hoy`.
>   - Muestra: **`Evidencias a corregir`** (resaltada con borde/fondo ámbar y badge `Requiere acción` solo cuando sea `> 0`), **`Por validar`**, **`Sin evidencia`** y **`Compromisos próximos / vencidos`**.
>   - Regla de ceros: todo valor en `0` se muestra en color neutro/atenuado (`var(--text-muted)`), nunca en rojo o ámbar.
>   - Al hacer clic en cada tarjeta, navega a `Mis actividades` o `Tubo` pre-filtrada por ese estado.
> - **Franja resumen de progreso (sin repetir la tabla de metas):**
>   - Tarjeta compacta con el **% de cumplimiento ponderado actual** (con barra y semáforo oficial de SGR en escala `0–120%`), referencia `80%`, rango del período y botón/enlace **`Ver mi progreso completo →`** hacia `Mi cumplimiento`.
> - **Bandeja rápida del día (`Pendientes prioritarios`):**
>   - Lista compacta (máximo 5 ítems) con actividades que requieren corrección o carga de evidencia y los compromisos de El Tubo vencidos o próximos a vencer, con acción directa (`Corregir`, `Subir evidencia`, `Ver en El Tubo`). Si no hay pendientes, muestra un estado vacío limpio.

### S2
> ### 2. Vista "Mi cumplimiento" / Progreso (foco evaluativo completo)
> Alinea esta vista con el mismo diseño moderno de la **Ficha resumen del funcionario** usada por Delegado y Coordinador (reutilizando los mismos componentes/partials y la misma fuente de cálculo):
> - **Encabezado (1 fila):**
>   - Título `Mi cumplimiento` + selector de **`Período`** inline con recarga automática al cambiar (elimina la tarjeta extra de `Período` y el botón `Consultar`) + rango de fechas del período.
>   - **Elimina la tarjeta redundante `Mis actividades`** (los 4 botones apilados que repetían el menú lateral).
> - **Bloque superior (2 columnas equilibradas):**
>   - **Columna izquierda — Cumplimiento del período:**
>     - Dona SVG de **Cumplimiento ponderado (0–120%)** con el semáforo oficial de SGR (`< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` mantener el arco al 100% en esmeralda con badge `+X% extra`).
>     - Muestra `Base de metas`, `Cumplimiento de su cargo` y ficha compacta del funcionario (Delegación y Cargo en pauta).
>   - **Columna derecha — KPIs operativos del período (grilla 2×2 clickeable):**
>     - `Aprobadas`, `Pendientes / En revisión`, `Rechazadas` y `Sin evidencia`, más el total de actividades registradas al pie. Al hacer clic, navega a `Mis actividades` filtrada. (Mantener `0` en color neutro, nunca en rojo para `Rechazadas: 0`).
> - **Tabla `Metas del período` (vive únicamente en esta vista):**
>   - Columnas: `Ítem`, `Ponderador`, `Meta` (si hubo prorrateo por ausencias, mostrar subtexto `Base: X · ajustada`), `Avance validado`, `Falta` (o `Completa` en verde si es `0`) y `Cumplimiento` (barra con semáforo 0–120% + `%` y fracción).
>   - Alinea a la derecha tanto los encabezados (`th`) como las celdas (`td`) de las columnas numéricas (`PONDERADOR`, `META`, `AVANCE VALIDADO`, `FALTA`).
> - **Bloque inferior (grilla de 2 columnas):**
>   - **Columna izquierda — `Ausencias del período` (nuevo en vista Funcionario):**
>     - Muestra el total de días hábiles registrados en el período, un badge de estado (`Ajuste proporcional aplicado` o `Sin ajuste en metas`) y el listado compacto de sus ausencias del período (tipo, rango de fechas y días hábiles) o un estado vacío limpio si no registra ausencias.
>   - **Columna derecha — `Felicitaciones y reclamos`:**
>     - Desglose compacto: `Base propia`, `Felicitaciones (N × +10 pts)` y `Reclamos (N × -30 pts)` mostrando el valor derecho en puntos (`0 pts`, `+10 pts`, `-30 pts`), `Resultado individual (0–120%)` y badge de ajuste neto.
>     - Mueve la explicación larga de la regla a un ícono tooltip `i` junto al título, muestra los últimos registros del período (si existen) y deja un enlace discreto `Ver felicitaciones y reclamos →`.

### S3
> ### 3. Correcciones transversales y consistencia
> - **Consistencia de iniciales en avatar:** corrige el desfase entre el avatar de la barra superior (`AN`) y el de la ficha (`AG` para *Andrés Godoy Aguirre*), usando la misma función de iniciales (Nombre + Primer Apellido) en todo el sistema.
> - **Sidebar y navegación:** asegúrate de tener acceso claro en el menú lateral bajo `PRINCIPAL` a **Inicio** y **Mi cumplimiento** (marcando correctamente el ítem activo en cada vista).
> - **Trato formal y temas:** cambia cualquier tuteo (ej. *"Te quedan 7 de 7 registros hoy"* → *"Le quedan 7 de 7 registros hoy"*) a trato formal (*usted*) y mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR.

### S4
> Refactoriza las dos vistas principales del rol **Funcionario** —**Inicio** (`cuentas/inicio`, actualmente "Mi ficha personal") y **Progreso / Mi cumplimiento** (`agenda/perfil`)— para eliminar la duplicación entre ambas, separar claramente la operación diaria de la evaluación del período e incorporar la sección de **Ausencias del período**, sin romper endpoints ni reglas de cálculo existentes.

## Tasks
- T1 [S1–S4] canonical read context, additive filters and security; employee scope tests — worker + parent — 4c84876 (done); Risk: item 2 (employee-private rows)
- T2 [S1,S3,S4] operational home template/assets — worker + parent — cb65066 (done)
- T3 [S2–S4] evaluation template reusing shared ficha components and employee self-profile — worker + parent — 4c71e58 (done)
- T4 [S1–S4] sidebar, avatar initials, integration, independent checks, browser and regression comparison — parent + gentle-ai-verify — 13bf525 plus final verification (done); Risk: items 2 and 3

## Log

### L1
Refactoriza las dos vistas principales del rol **Funcionario** —**Inicio** (`cuentas/inicio`, actualmente "Mi ficha personal") y **Progreso / Mi cumplimiento** (`agenda/perfil`)— para eliminar la duplicación entre ambas, separar claramente la operación diaria de la evaluación del período e incorporar la sección de **Ausencias del período**, sin romper endpoints ni reglas de cálculo existentes.

### 1. Vista "Inicio" (foco operativo del día a día)
Reemplaza la repetición de la tabla de metas en `cuentas/inicio` por un tablero operativo liviano:
- **Encabezado (1 fila):**
  - Izquierda: título `Inicio` (o `Mi día`) + fecha actual y período activo en texto sutil.
  - Derecha:
    - Indicador compacto de **Cupo diario compartido** (elimina la tarjeta gigante de `Límite diario`): muestra `X de 7 disponibles hoy` + puntos visuales de uso + tooltip `i` (*"Límite diario compartido entre actividades y compromisos de El Tubo"*). Si llega a `0`, deshabilita ambos botones de ingreso con tooltip explicativo.
    - Botón secundario **`+ Ingresar compromiso`** (hacia nuevo compromiso en El Tubo).
    - Botón primario **`+ Registrar actividad`** en verde esmeralda sobrio.
- **KPIs de acción (grilla de 4 tarjetas clickeables):**
  - Elimina la tarjeta duplicada de `Semáforo de hoy`.
  - Muestra: **`Evidencias a corregir`** (resaltada con borde/fondo ámbar y badge `Requiere acción` solo cuando sea `> 0`), **`Por validar`**, **`Sin evidencia`** y **`Compromisos próximos / vencidos`**.
  - Regla de ceros: todo valor en `0` se muestra en color neutro/atenuado (`var(--text-muted)`), nunca en rojo o ámbar.
  - Al hacer clic en cada tarjeta, navega a `Mis actividades` o `Tubo` pre-filtrada por ese estado.
- **Franja resumen de progreso (sin repetir la tabla de metas):**
  - Tarjeta compacta con el **% de cumplimiento ponderado actual** (con barra y semáforo oficial de SGR en escala `0–120%`), referencia `80%`, rango del período y botón/enlace **`Ver mi progreso completo →`** hacia `Mi cumplimiento`.
- **Bandeja rápida del día (`Pendientes prioritarios`):**
  - Lista compacta (máximo 5 ítems) con actividades que requieren corrección o carga de evidencia y los compromisos de El Tubo vencidos o próximos a vencer, con acción directa (`Corregir`, `Subir evidencia`, `Ver en El Tubo`). Si no hay pendientes, muestra un estado vacío limpio.

### 2. Vista "Mi cumplimiento" / Progreso (foco evaluativo completo)
Alinea esta vista con el mismo diseño moderno de la **Ficha resumen del funcionario** usada por Delegado y Coordinador (reutilizando los mismos componentes/partials y la misma fuente de cálculo):
- **Encabezado (1 fila):**
  - Título `Mi cumplimiento` + selector de **`Período`** inline con recarga automática al cambiar (elimina la tarjeta extra de `Período` y el botón `Consultar`) + rango de fechas del período.
  - **Elimina la tarjeta redundante `Mis actividades`** (los 4 botones apilados que repetían el menú lateral).
- **Bloque superior (2 columnas equilibradas):**
  - **Columna izquierda — Cumplimiento del período:**
    - Dona SVG de **Cumplimiento ponderado (0–120%)** con el semáforo oficial de SGR (`< 50%` rojo, `50–79%` ámbar, `80–100%` verde esmeralda; sobre `100%` hasta `120%` mantener el arco al 100% en esmeralda con badge `+X% extra`).
    - Muestra `Base de metas`, `Cumplimiento de su cargo` y ficha compacta del funcionario (Delegación y Cargo en pauta).
  - **Columna derecha — KPIs operativos del período (grilla 2×2 clickeable):**
    - `Aprobadas`, `Pendientes / En revisión`, `Rechazadas` y `Sin evidencia`, más el total de actividades registradas al pie. Al hacer clic, navega a `Mis actividades` filtrada. (Mantener `0` en color neutro, nunca en rojo para `Rechazadas: 0`).
- **Tabla `Metas del período` (vive únicamente en esta vista):**
  - Columnas: `Ítem`, `Ponderador`, `Meta` (si hubo prorrateo por ausencias, mostrar subtexto `Base: X · ajustada`), `Avance validado`, `Falta` (o `Completa` en verde si es `0`) y `Cumplimiento` (barra con semáforo 0–120% + `%` y fracción).
  - Alinea a la derecha tanto los encabezados (`th`) como las celdas (`td`) de las columnas numéricas (`PONDERADOR`, `META`, `AVANCE VALIDADO`, `FALTA`).
- **Bloque inferior (grilla de 2 columnas):**
  - **Columna izquierda — `Ausencias del período` (nuevo en vista Funcionario):**
    - Muestra el total de días hábiles registrados en el período, un badge de estado (`Ajuste proporcional aplicado` o `Sin ajuste en metas`) y el listado compacto de sus ausencias del período (tipo, rango de fechas y días hábiles) o un estado vacío limpio si no registra ausencias.
  - **Columna derecha — `Felicitaciones y reclamos`:**
    - Desglose compacto: `Base propia`, `Felicitaciones (N × +10 pts)` y `Reclamos (N × -30 pts)` mostrando el valor derecho en puntos (`0 pts`, `+10 pts`, `-30 pts`), `Resultado individual (0–120%)` y badge de ajuste neto.
    - Mueve la explicación larga de la regla a un ícono tooltip `i` junto al título, muestra los últimos registros del período (si existen) y deja un enlace discreto `Ver felicitaciones y reclamos →`.

### 3. Correcciones transversales y consistencia
- **Consistencia de iniciales en avatar:** corrige el desfase entre el avatar de la barra superior (`AN`) y el de la ficha (`AG` para *Andrés Godoy Aguirre*), usando la misma función de iniciales (Nombre + Primer Apellido) en todo el sistema.
- **Sidebar y navegación:** asegúrate de tener acceso claro en el menú lateral bajo `PRINCIPAL` a **Inicio** y **Mi cumplimiento** (marcando correctamente el ítem activo en cada vista).
- **Trato formal y temas:** cambia cualquier tuteo (ej. *"Te quedan 7 de 7 registros hoy"* → *"Le quedan 7 de 7 registros hoy"*) a trato formal (*usted*) y mantén soporte completo para **modo oscuro y modo claro** con los tokens de SGR.

### L2
T1 backend complete: new `cuentas/inicio_funcionario.py` canonical helper composes shared ficha, quota, own activities and deadlines; `agenda:perfil` exposes same ficha payload for self; optional `estado`/`periodo` on `mis_actividades`; own Tubo grouped urgent filter uses existing valid query params; 19 new focused tests green plus 13 existing search/filter regressions. T4 initials/nav: single `Usuario.iniciales` property; topbar, account card, all file avatars and indicators use it; `Inicio` and `Mi cumplimiento` added under PRINCIPAL. 26 focused tests green. Pre-existing unrelated failures remain in `test_reconocimientos_integracion` (2) and `test_seguimiento` detail; see earlier feature notes. No UI home/progress yet.

### L3 (T3 progress view)
T3 extracted reusable ficha partials (`periodo`, `dona`, `cumplimiento`, `kpis`, `metas`, `ausencias`, `reconocimientos`) and `ficha_funcionario_base` now composes them; `agenda:perfil` uses the same partials with title Mi cumplimiento, one-row auto-submit period selector, SVG donut official thresholds 0–120 and 100 cap/extra badge, clickable KPI cards with neutral zeros, numeric right alignment, one Metas del período table, employee identity and absence/recognition panels. Removed old period card, Consultar, tutorial copy and Mis actividades stack. New public UI contract tests: RED 37 failures/8 errors, GREEN 16 passed; broader perfil/shared suite 130 ran, 128 passed with only the two pre-existing dashboard-assertion failures in `test_reconocimientos_integracion`. Shared ficha and Delegate/Coordinator tests stayed green. No endpoints or computations changed. Commit pending after final integration.

### L4 (T2 home view)
T2 replaced the duplicated home with operational Inicio: header date/period + canonical shared quota with visual dots and accessible details info + two ingress buttons (native disabled when quota/absence blocks) + active-absence explanation; four action cards with neutral zero + amber highlight/badge only when correction count positive; compact progress bar official 0–120 and 80% guide + complete progress link; max-5 priority mixed tray. Old goal table, Semáforo de hoy and huge limit card removed; formal copy. RED 12 failures/1 error, GREEN 36 tests incl. canonical contract and quota/absence regressions. `test_navegacion` obsolete legacy label assertion updated for active sidebar marker; files included in final integration check.

### L5 (integrated verification)
Commits from b54dba1: 13bf525 (shared initials/nav), 4c84876 (canonical context/filters), 4c71e58 (shared progress components/Mi cumplimiento), cb65066 (operational Inicio). Combined affected suite ran 213 tests, 211 passed, only 2 pre-existing dashboard-assertion failures remain in `test_reconocimientos_integracion` (same baseline failures). Independent `gentle-ai-verify` read task docs and diff: no blockers; ran 43 + 46 + 44 focused probes all green and validated S1–S4, risk items 2 and 3. Browser at 127.0.0.1:8021 verified light/dark tokens, home cards/four actions/7 dots/neutral zeros/Requiere acción only >0, progress link, Mi cumplimiento donut/score/empty state/zero neutral/right alignment/period auto reload closed-period, clickable KPI link opens filtered Mis actividades with visible Estado/Período chips/reset, single active sidebar and initials FC. The shared ficha visual modernization (donut and tooltip) also applies to Delegate/Coordinator and all 46 shared tests stayed green. No endpoints or calculations changed.

### L6 (tooltip de cupo)
Usuario reportó que el icono «i» del cupo no mostraba texto. Diagnóstico en navegador: `.delegado-shell .hero p { display:none }` ocultaba también el párrafo dentro de `<details>`. Se añade override de mayor especificidad para `details[open] .inicio-f-info-texto`, bust de cache v3 y test de regresión (RED observado, 12/12 en el archivo UI y 21 con backend). Además se eliminó el override móvil que desplazaba el tooltip fuera del viewport: a 466 CSS px queda entre x=15 y x=275 sin overflow horizontal, visible y abierto tras pulsar. El límite se reinicia a las 00:00 de America/Santiago (código canónico en `actividades/cupos.py`).
