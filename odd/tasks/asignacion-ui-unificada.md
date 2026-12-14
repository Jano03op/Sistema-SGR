# Unified Delegate assignment UI
Branch `feat/asignacion-ui-unificada` from `323a914`, worktree `.worktrees/main-dashboard-merge`.
Do not stage the pre-existing local patches, publish, or change endpoint paths or write rules.

## Specs
- S1: “Mueve el indicador de **Cupo diario (`7 de 7 disponibles`)** al encabezado principal de la página (a la derecha del título `Asignar actividad`, arriba de las pestañas), de modo que sea siempre visible tanto en *Actividad del período* como en *Solicitud territorial / El Tubo*.” “Límite diario compartido entre actividades y compromisos”. “Elimina el título secundario redundante `Nuevo compromiso` dentro de la segunda pestaña”.
- S2: “usa el mismo ancho y estructura en ambas pestañas (grilla limpia de 2 columnas para campos cortos y ancho completo para descripciones).” “si no, elimínala y usa un contenedor centrado de ancho máximo (`max-w-4xl`) para mejor lectura.” “Usa únicamente asterisco `*` para campos obligatorios y `(opcional)` inline solo cuando aporte claridad.” “coloca siempre el botón secundario (`Cancelar` / `Volver`) a la izquierda y el botón primario (`Asignar actividad` / `Ingresar compromiso`) a la derecha, usando el mismo tono de verde esmeralda sobrio del sistema.”
- S3: “Corrige las tildes en los labels: `Ítem *`, `Acción`, `Descripción *`.” “Dale ancho completo (o 2 columnas bien distribuidas) al campo `Acción`”. “Reemplaza el `<fieldset>` con borde nativo de `\"Vínculo comunal (opcional)\"` por una sección con separador sutil y título consistente”.
- S4: “organiza `Territorio`, `Origen`, `Área / persona` y `Dependencia externa` en una grilla de 2 columnas (o dentro de un acordeón colapsable `\"Datos adicionales (opcionales)\"`)”. “alinea correctamente el ícono dentro del campo de búsqueda y aclara (o unifica si corresponde) su relación con `Junta de vecinos (si corresponde)`.”
- S5: “cambia `\"Selecciona una opción\"` por `\"Seleccione una opción\"` en todos los `<select>` de ambas pestañas.”
- S6: “sin alterar los endpoints ni validaciones de backend.”

## Tasks
- T1 · S1 scaffold, S2–S4, S6 · done · Worker/parent/verifier · shared Delegate page and form layout · `224e09f`.
- T2 · S1, S5–S6 · done · Worker/parent/verifier · real recipient quota and localized select labels · `d5e052f`.
- T3 · S1–S6 · done · Parent · functional and browser review and width fix · `72b27c4`.

## Log
- L1:

> bien ahora sigue con 
> Unifica y refactoriza la UI/UX de los formularios **Asignar actividad** (`Actividad del período` y `Solicitud territorial / El Tubo`) para que compartan exactamente el mismo lenguaje visual, jerarquía y reglas de interacción, sin alterar los endpoints ni validaciones de backend.
>
> ### 1. Encabezado global con Cupo Diario compartido
> - Mueve el indicador de **Cupo diario (`7 de 7 disponibles`)** al encabezado principal de la página (a la derecha del título `Asignar actividad`, arriba de las pestañas), de modo que sea siempre visible tanto en *Actividad del período* como en *Solicitud territorial / El Tubo*.
> - Incluye un texto breve debajo o en tooltip: *"Límite diario compartido entre actividades y compromisos"*.
> - Elimina el título secundario redundante `Nuevo compromiso` dentro de la segunda pestaña (la pestaña activa ya indica el modo).
>
> ### 2. Unificar el sistema de diseño en ambas pestañas
> - **Layout consistente:** usa el mismo ancho y estructura en ambas pestañas (grilla limpia de 2 columnas para campos cortos y ancho completo para descripciones). Si mantienes la tarjeta lateral `Resumen de registro`, muéstrala en ambas pestañas con datos útiles (Funcionario, Delegación, Ítem, Fecha y Cupo restante); si no, elimínala y usa un contenedor centrado de ancho máximo (`max-w-4xl`) para mejor lectura.
> - **Etiquetas limpias:** elimina las líneas extra con las palabras `"Obligatorio"` y `"Opcional"` debajo de cada label. Usa únicamente asterisco `*` para campos obligatorios y `(opcional)` inline solo cuando aporte claridad.
> - **Orden de botones unificado:** coloca siempre el botón secundario (`Cancelar` / `Volver`) a la izquierda y el botón primario (`Asignar actividad` / `Ingresar compromiso`) a la derecha, usando el mismo tono de verde esmeralda sobrio del sistema.
>
> ### 3. Ajustes específicos en "Actividad del período"
> - Corrige las tildes en los labels: `Ítem *`, `Acción`, `Descripción *`.
> - Dale ancho completo (o 2 columnas bien distribuidas) al campo `Acción` para eliminar el espacio muerto a la derecha.
> - Reemplaza el `<fieldset>` con borde nativo de `"Vínculo comunal (opcional)"` por una sección con separador sutil y título consistente con el resto de la app.
>
> ### 4. Ajustes específicos en "Solicitud territorial / El Tubo"
> - **Compacta los campos opcionales:** organiza `Territorio`, `Origen`, `Área / persona` y `Dependencia externa` en una grilla de 2 columnas (o dentro de un acordeón colapsable `"Datos adicionales (opcionales)"`) para reducir drásticamente el scroll vertical.
> - **Corrige el input de Organización comunal:** alinea correctamente el ícono dentro del campo de búsqueda y aclara (o unifica si corresponde) su relación con `Junta de vecinos (si corresponde)`.
>
> ### 5. Consistencia de micro-copy
> - Unifica todo a trato formal (*usted*): cambia `"Selecciona una opción"` por `"Seleccione una opción"` en todos los `<select>` de ambas pestañas.

- L2: Both existing Delegate write paths consume the selected Funcionario's same canonical quota; absent a selection, show a truthful prompt, not an assumed balance. Keep personal and legacy flows unchanged. Do not merge the prior Tubo branch or include pre-existing uncommitted patches.
- L3: T1 `224e09f`: 59 tests green after wiring both pages. Independent RED found loss of pre-existing `novalidate` on the period form; a public RED/GREEN retained that attribute only for period and a direct POST probe confirmed error/value retention. Personal/legacy markup guards kept. The older adjacent suites had three baseline-reproduced failures unrelated to these routes. T1 boundary 336 changed lines; broader origin/main cumulative history includes earlier work.
- L4: T2 `d5e052f` (439 changed lines including the Node fixture) uses the canonical selected-recipient read and scoped query, no admissions modified. Parent RED/GREEN pinned not confusing the logout form with the assignment form. 60 Django + Node green; detached scratch `8a7dfe6` equals staged tree; independent 28 Django + Node + 1 disclosure-probe green. Eight old-route concrete HTML/status comparisons are unchanged (except normalized CSRF). Explicit view hunk staging preserved other local code untouched. T3 needs real-browser interaction and visual verification.
- L5: Ego Lite caught intrinsic-width differences from the parent's flex layout: 896 vs 875.63 px at 1440. Explicit shared width + matching cache version fixed it in `72b27c4`. Browser verified both at exactly 896 px desktop and 358 px inside a 390 px viewport, icon in field, desktop two columns and mobile one, formal empty labels, equal recipient quota 7/7 across tabs, emerald/order, and no loss of typed text when quota updates on the same page. Final 17 focused Django + Node green. Preview job-65 (localhost:8017) kept activity tab in Ego Lite space 7; synthetic data only. No merge/push. Review boundaries: `224e09f`, `d5e052f`, `72b27c4` against `323a914`.
- L6: User asked to remove the manual `Junta de vecinos (si corresponde)` field, since the community organization catalog already covers it. `9e6da52` removes only the visible field in the new Delegate commitment form; historical display and legacy POST compatibility stay. Scoped RED then 36 green.
- L7: User reported item choices did not follow the chosen recipient. `f75e794` scopes the presentation queryset to the Funcionario's cargo on both authorized forms, preserves a submitted incompatible item to expose the canonical model error, and updates options in place from the same GET response. Browser RED exposed `elements.item` resolving to the collection method; fixed with `namedItem`. Fake hosted product checks: at 1440 the demo recipient cargo AP ADM. and G. Social each offered only their six items, incompatibles cleared, quota preserved. Independent clean-worktree verifier: 29 Django + Node + five probes green, with no options leak, no writes from rejected POSTs, legacy/personal unchanged. Final focused 29 + Node green. Review boundaries `9e6da52`, `f75e794`.
