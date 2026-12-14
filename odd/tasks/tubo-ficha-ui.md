# El Tubo and Ficha de seguimiento UI
Branch `feat/tubo-ficha-ui` from `1623e59`, at `.worktrees/main-dashboard-merge`. Keep unrelated local edits out of work-unit commits.
No push or deployment. Validate with isolated Django tests and Ego Lite.

## Specs
- S1: “Convierte las 4 tarjetas (*En seguimiento, Vencidas, Por vencer, Realizadas*) en filtros rápidos clickeables.” “Agrega estado visual claro de hover y activo (borde resaltado / fondo sutil) y permite desactivar el filtro haciendo clic nuevamente.” Confirmed “Solo compromisos abiertos”.
- S2: “Reduce el bloque de filtros a **una sola fila horizontal** visible por defecto”. “Input de búsqueda (`Buscar solicitud...`).” “Select de **Estado operativo**.” “Select de **Plazo / urgencia**.” “Botón **\"Más filtros\"** (con contador si hay filtros secundarios activos)”. “Botón **\"Aplicar\"** (y **\"Limpiar\"** si hay filtros activos).” “Elimina el texto auxiliar innecesario debajo de los botones.” Confirmed “Solo filtros existentes”.
- S3: “reserva los badges con colores fuertes (rojo, ámbar, verde) únicamente para la columna `COMPROMISO / PLAZO`. En `ESTADO / EVIDENCIA`, usa badges neutros o texto limpio con un indicador sutil (punto de color)”; “saca el botón `\"Revisar evidencia\"` que aparece incrustado debajo de la descripción”; “cambia *\"Seleccioná una actividad...\"* a *\"Seleccione una actividad...\"*”.
- S4: “al abrirse debe superponerse sobre la tabla con sombra y backdrop sutil, sin comprimir ni deformar las columnas de la tabla de fondo.” “reemplaza el botón de ancho completo `\"Cerrar resumen\"` por un botón de ícono `×` discreto”; “mantén `\"Gestionar solicitud\"` como acción primaria”; “Si `\"Registrar avance\"` no abre un formulario inline dentro del mismo drawer, elimínalo o conviértelo en un enlace secundario claro hacia la sección de avance.” “fusiona `\"Último avance / observaciones\"` y `\"Trazabilidad\"` cuando muestren exactamente el mismo evento y timestamp.” “`\"Ver historial completo →\"`”.
- S5: “Ajusta el verde primario de los botones (`Aplicar`, `Gestionar solicitud`) a un tono esmeralda más sobrio/desaturado que armonice con la paleta cálida/borgoña del tema oscuro, manteniendo contraste WCAG AA.”
- S6: “Refactoriza la UI/UX de la vista **Ficha de seguimiento** (`/actividades/solicitudes/<id>/`) para reducir la sobrecarga visual y evitar errores al operar múltiples formularios. Mantén intactos los endpoints, validaciones y reglas de negocio actuales.” “**única tarjeta de acciones con pestañas (tabs)**: `Actualizar avance` (activa por defecto) | `Reasignar` | `Reprogramar plazo`.” “Mantén la tarjeta de **\"Resultado y metas\"** arriba como bloque informativo compacto e independiente.”
- S7: “**Elimina la barra de anclas subrayadas**” “**`Vencida hace 7 días · Crítica`**”; “`Nombre Apellido (Cargo)`** (o `Nombre Apellido — correo`)”; “todo el copy use trato formal consistente (*usted*: *\"Seleccione...\"*, *\"Elija...\"*)”; “Aplica el mismo tono de verde esmeralda sobrio del sistema al botón primario `\"Guardar avance\"`”.
- S8: “sin alterar la lógica de negocio ni los endpoints existentes.” “y termina la revision con ego lite”.

## Tasks
- T1 · S1–S2, S5, S8 · done · Worker + parent + verifier · KPI filters and toolbar · `cb821da`; visual checks assigned to T4.
- T2 · S3–S5, S8 · done · Worker + parent + verifier · Table and drawer · `b220adf`; visual checks assigned to T4.
- T3 · S6–S8 · done · Worker + parent + verifier · Ficha detail · `5652068`; visual checks assigned to T4.
- T4 · S1–S8 · done · Parent · End-to-end Ego Lite review and browser regression fix · `323a914`.

## Log
- L1:

> despues sigue conRefactoriza la UI/UX de la vista principal de **El Tubo** y su panel lateral (**Resumen de seguimiento**) sin alterar la lógica de negocio ni los endpoints existentes. Aplica estos cambios concretos:
>
> ### 1. KPIs interactivos (tarjetas superiores)
> - Convierte las 4 tarjetas (*En seguimiento, Vencidas, Por vencer, Realizadas*) en filtros rápidos clickeables.
> - Agrega estado visual claro de hover y activo (borde resaltado / fondo sutil) y permite desactivar el filtro haciendo clic nuevamente.
>
> ### 2. Compactar barra de filtros
> - Reduce el bloque de filtros a **una sola fila horizontal** visible por defecto:
>   - Input de búsqueda (`Buscar solicitud...`).
>   - Select de **Estado operativo**.
>   - Select de **Plazo / urgencia**.
>   - Botón **"Más filtros"** (con contador si hay filtros secundarios activos) que despliegue en un panel colapsable o popover los filtros restantes (*Prioridad, Resultado, Responsable, Territorio, Origen, Área y Rango compartido*).
>   - Botón **"Aplicar"** (y **"Limpiar"** si hay filtros activos).
> - Elimina el texto auxiliar innecesario debajo de los botones.
>
> ### 3. Jerarquía visual de la tabla
> - **Elimina el doble semáforo:** reserva los badges con colores fuertes (rojo, ámbar, verde) únicamente para la columna `COMPROMISO / PLAZO`. En `ESTADO / EVIDENCIA`, usa badges neutros o texto limpio con un indicador sutil (punto de color) para que no compitan visualmente.
> - **Unifica la altura de las filas:** saca el botón `"Revisar evidencia"` que aparece incrustado debajo de la descripción en filas puntuales y muévelo a una acción consistente (columna de acciones o dentro del drawer lateral).
> - **Unifica el tono del micro-copy:** cambia *"Seleccioná una actividad..."* a *"Seleccione una actividad..."* (trato formal consistente en toda la app).
>
> ### 4. Drawer lateral ("Resumen de seguimiento")
> - **Conviértelo en overlay:** al abrirse debe superponerse sobre la tabla con sombra y backdrop sutil, sin comprimir ni deformar las columnas de la tabla de fondo.
> - **Header limpio:** reemplaza el botón de ancho completo `"Cerrar resumen"` por un botón de ícono `×` discreto en la esquina superior derecha, alineado con el título del drawer.
> - **Acciones sin ambigüedad:** mantén `"Gestionar solicitud"` como acción primaria. Si `"Registrar avance"` no abre un formulario inline dentro del mismo drawer, elimínalo o conviértelo en un enlace secundario claro hacia la sección de avance.
> - **Elimina redundancia en el contenido:** fusiona `"Último avance / observaciones"` y `"Trazabilidad"` cuando muestren exactamente el mismo evento y timestamp. Reemplaza el texto *"Historial completo en el detalle autorizado"* por un enlace directo: `"Ver historial completo →"`.
>
> ### 5. Consistencia de color (Dark mode)
> - Ajusta el verde primario de los botones (`Aplicar`, `Gestionar solicitud`) a un tono esmeralda más sobrio/desaturado que armonice con la paleta cálida/borgoña del tema oscuro, manteniendo contraste WCAG AA.

- L2:

> despues de modificar el tubo sigue con Refactoriza la UI/UX de la vista **Ficha de seguimiento** (`/actividades/solicitudes/<id>/`) para reducir la sobrecarga visual y evitar errores al operar múltiples formularios. Mantén intactos los endpoints, validaciones y reglas de negocio actuales.
>
> ### 1. Consolidar los 3 formularios de la columna derecha
> - En lugar de apilar simultáneamente *"Actualizar avance"*, *"Reasignar actividad"* y *"Reprogramar plazo"* abiertos al mismo tiempo:
>   - Agrupa las 3 operaciones en una **única tarjeta de acciones con pestañas (tabs)**: `Actualizar avance` (activa por defecto) | `Reasignar` | `Reprogramar plazo`.
>   - Mantén la tarjeta de **"Resultado y metas"** arriba como bloque informativo compacto e independiente.
> - De esta forma solo existe un botón de envío visible a la vez y la página recupera una altura proporcionada.
>
> ### 2. Limpiar el encabezado
> - **Elimina la barra de anclas subrayadas** (*Datos de la solicitud, Actualizar avance, Reprogramar plazo, Historial de seguimiento*), ya que al consolidar los formularios en pestañas deja de ser necesaria.
> - **Acorta el badge de alerta de plazo:** reemplaza el texto repetitivo (*"Plazo: Vencida · La fecha límite ya pasó. Solicitud vencida · crítica · Está vencida hace 7 días"*) por un formato conciso y escaneable: **`Vencida hace 7 días · Crítica`**.
>
> ### 3. Mejorar legibilidad del selector de responsable
> - En el formulario de **Reasignar actividad**, cambia las opciones del `<select>` de `Nuevo responsable` para mostrar **`Nombre Apellido (Cargo)`** (o `Nombre Apellido — correo`) en lugar de mostrar solo el correo electrónico (`funcionario.centro@sgr.demo`).
>
> ### 4. Consistencia visual y micro-copy
> - Asegura que todo el copy use trato formal consistente (*usted*: *"Seleccione..."*, *"Elija..."*).
> - Aplica el mismo tono de verde esmeralda sobrio del sistema al botón primario `"Guardar avance"` para mantener coherencia con la vista de **El Tubo**.  y termina la revision con ego lite

- L3: “Solo compromisos abiertos”; “Solo filtros existentes”.
- L4: T1 `cb821da` passed 50 Django tests after fixing a missing template tag and updating stale asset versions. Independent candidate 14 and baseline search 5 passed; URL roundtrip and WCAG white-on-emerald ratios 6.836:1 / 5.435:1 passed. Worker timed out mid-edit; parent completed and verified. User-requested browser round assigned to T4. This local slice is 247 changed lines; integrated history since origin/main contains prior dashboard work and is not the T1 review boundary.
- L5: T2 `b220adf` passed 84 Django checks, Node drawer and theme checks, plus independent 12 candidate and 12 baseline Django role/flow checks. Updated the old aside contract to dialog in the parent after confirming the one stale test failed. This unit exceeds ~400 changes due to rewriting the isolated Node fixture while leaving unchanged legacy behavior covered; UI/JS/tests stay together. No Django handlers changed in this commit. Browser check T4 remains.
- L6: T3 `5652068`: Node controller and overlay checks passed; Django reported 102 of 104 passing, two required-field assertions with identical failure IDs in archived `b220adf`. Independent exact alert (seven days plus singular and bell behavior) and reprogramming: 8 passing. Results and tabs are separate, bound reprogramming errors and deep links preserved. This slice exceeds ~400 largely due isolated test fixture lines and is kept together with its JS, templates, docs, and label-only form change. No endpoint or business validation changes. T4 browser preview restarted with the existing isolated fictitious DB, repo working changes not part of these commits stay untouched.
- L7: Ego Lite space 3 verified all four quick toggles, advanced disclosure, the uncompressed table behind the modal, backdrop/close/Escape/focus return, role-gated management and history links, three action tabs with one form visible, named choices, exact 7-day badge, and shared computed dark emerald rgb(55, 99, 83). At 390 px neither document overflowed; table scrolling stays internal, drawer fits. Browser RED exposed real same-page fragment changes not activating their tab; Node harness then emitted hashchange on Window to reproduce. Fix `323a914` binds Window, updates asset versions, and aligns tabs on desktop. Browser GREEN for links/hash/keyboard/mobile, 7 focused Django and 2 Node suite files passed. Local preview http://127.0.0.1:8017/actividades/solicitudes/37/ opened with fictional data only and retained in Ego Lite. Four slice commits `cb821da`, `b220adf`, `5652068`, `323a914` relative to `1623e59`. No push or merge to main; no unrelated local changes included.
