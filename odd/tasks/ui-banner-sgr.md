# UI: banner, botones y estados del listado

Goal: apply the approved artboards in `design/metas-asignaciones/` to the real SGR templates, using only the existing design tokens. Owner: parent panel. Branch: `feat/integracion-asignaciones-nan1`.

## Specs

S1. «empieza con la implementacion» — implement the artboards in the real templates, keeping the project's tokens; no new colours.

S2. «hay mucho q mejorar cambia los enlaces rojos por botones, mantengamos un estilo en conjunto con las otras vistas como el banner, el side panel tine mucha info basura» — accent text links used as actions become buttons; the banner look is shared across views; dense side panels lose non-actionable prose.

S3. «usa las skill de revision de ui y aplica las mejoras» — the reviewed defects: horizontal overflow on narrow screens, touch targets under 44 px, missing empty/loading/permission/closed-period states, and a decorative search field that is not a field.

S4. «actualizer le banner quiero el diseño igual al stitch solo aplica cambio de color de fondo al de SGR» — the reference layout is followed; only the palette is SGR's.

## Tasks

T1 | S1, S2, S4 | banner on the assignments screen, shared component styles | done | banner decided as the existing .hero gradient; metas.css presentation block appended; indicadores suite 128 tests OK, check clean, diffcheck clean
T2 | S1, S3 | recognition list: chips, context, empty/loading/permission/closed states | done | Limpiar as button, filter chip, explanatory empty state, 44px targets; 18 module tests OK and the organizacion module suite exit 0
T3 | S2, S4 | metas screen: table density and person cards | pending
T4 | S3 | shared adapt fixes: narrow layout and 44 px targets | pending

## Log

L1. Original instruction, verbatim: «empieza con la implementacion». Approved inputs: `design/metas-asignaciones/01-oscuro-tokens.html` … `05-estados.html`, `design/system.md` tokens, and the interface-craft-workflow findings recorded in `odd/tasks/integracion-asignaciones-nan1.md` (L9am). Constraint: no new colours, no behaviour change beyond presentation and states.
L2. Banner decision, human choice «Alinear el artboard al banner real granate». Evidence that drove it: the project already defines the banner as a brand gradient, `.hero{background:linear-gradient(135deg,var(--nav-2),var(--nav));color:#fff}` at agenda/static/agenda/base.css:62, and the action button as `.btn{background:var(--action);color:var(--accent-fg)}` at line 65; the artboards had drawn it as a plain surface card instead, so implementing them literally would have made two screens diverge from every other view. Consequences recorded: base.css is not touched, .hero is reused as the single banner, and the four artboards were updated to the granate gradient with white text, translucent chips and a 22% white separator, so the reference now matches what will ship. T1 slice applied, presentation only: agenda/static/agenda/metas.css gains an appended block for hero tag contrast, 44px targets on the delegation, period and person chips and on the contextual buttons, a wrapping contextual button group, contained horizontal table scroll and anywhere wrapping, plus a narrow-screen rule at 640px. No markup, view, URL, permission, model or behaviour change. Risk declared: metas.css is also loaded by the other indicator pages, so the shared style surface is item 3 of the risk list and the indicator suite is being run for it. Verification pending, no commit.
L3. T2 slice, presentation and states on the recognition list. Files: new organizacion/static/organizacion/reconocimientos.css loaded through the page's own extra_head block, so no shared stylesheet is touched this time; and templates/organizacion/felicitacion_reclamo_list.html. Changes: "Limpiar" stopped being a bare accent link and became a secondary button keeping its exact href and the period parameter, which is the S2 instruction in the real UI; a filter chip appears when a person is selected, built only from context the view already passes, so no view change; the bare "Sin registros." cell became an explanatory empty state that distinguishes a person with no records, a search with no matches and a list with no records yet, which is the Harden finding; and pagination and list actions got a 44px target with long tokens wrapping inside the contained table scroll. Not designed and not claimed: a loading state does not apply because the page is server rendered. Verification so far: organizacion.tests.test_integracion_reconocimientos 18 tests OK and check clean; the full organizacion module suite is running before this unit is considered closed. No commit yet.
