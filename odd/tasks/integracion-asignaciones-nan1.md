# Individual assignments integration — Nan1
Objective: integrate the existing workflow through two user-selected Nan1 panels; parent owns scope and tracking.
Branch: feat/integracion-asignaciones-nan1, base 44dc1d6743a5887c63865b1f8b49514e04fdfe0e. Delivery: auto-chain / feature-branch-chain, reviewable local commits; no push/merge/deploy. Runner: isolated Python/Django, DJANGO_DB_NAME=:memory:.

## Specs
S1. User orchestration: «ya abri dos paneles con gentle-shell y perfil Nan1, soluciona lo de git procede con el plan». «la idea es ahorrar los tokens de gpt y usar los de Nan». Runtime model verification precedes writes; no implicit model/profile/provider changes.
S2. «Incorporar en la navegación existente:
- Ítems y plantillas: catálogo y exigencias de referencia del cargo.
- Asignaciones individuales: cantidad y ponderación de cada funcionario.
- Felicitaciones y reclamos: registros y ajustes personales.
Verificación: ingresar como Delegado y Administrador y comprobar los enlaces desde páginas reales, no renderizando una plantilla aislada.»
S3. «Desde Ítems y Metas, ofrecer “Ver asignaciones de este cargo”. Desde la asignación, permitir volver a su plantilla.
Mantener clara la separación:
- Editar la plantilla no sobrescribe asignaciones personales.
- Editar una asignación no cambia a sus compañeros.
- Renombrar la copia masiva para indicar su alcance: “Completar asignaciones faltantes de esta delegación”.
- Corregir su confirmación para contar funcionarios, no filas de metas.
Verificación: navegación entre ambas vistas y ausencia de cambios involuntarios en otras personas.»
S4. «Mantener delegación, funcionario y período al cambiar de vista.
- El cargo se deriva del funcionario.
- Cambiar de delegación limpia selecciones incompatibles.
- Desde el detalle personal del Delegado, abrir la asignación exacta.
- Desde la asignación, volver al resultado correspondiente.
- Para el Administrador, enlazar al resumen nominal autorizado; no a una ruta exclusiva del Delegado.
Verificación: enlaces correctos, períodos cerrados en solo lectura y ningún salto silencioso al primer funcionario.»
S5. «Agregar el filtro por funcionario dentro del alcance autorizado y conservarlo al buscar o paginar.
Desde la asignación o resultado:
- Ver felicitaciones y reclamos de esta persona.
- Registrar, solo para quien ya tiene permiso.
- Ver metas de referencia de reconocimientos.
Importante: el período de evaluación admite fechas arbitrarias; las metas y alertas de reconocimientos usan trimestres calendario. Se mostrarán diferenciados, sin convertir uno en otro silenciosamente.
Se conservan +10/−30, límite 0–120, respaldos privados y permisos actuales. El filtro personal no cambia por sí mismo quién puede consultar registros.»
S6. «Plantilla → funcionario → asignación → resultado → reconocimientos → regreso, manteniendo el contexto.
Incluir:
- Dos compañeros con cantidades y avances distintos.
- Asignación inexistente.
- Período cerrado.
- Acceso a otra delegación rechazado.
- CSS, navegación y formularios.
Cada parte tendrá su propio diff, pruebas y commit revisable.»

## Tasks
T0 | S1 | parent Git + Nan1 handshake | done | both panels nan/deepseek-v4-flash; main is ancestor, 0 behind/19 ahead at44dc1d; isolated runner confirmed; no merge needed.
T1 | S2 | Nan1 implementation, independent verification | in_progress | real navigation; tests/docs with behavior; commit pending.
T2 | S3 | Nan1 implementation, independent verification | pending | template links and explicit additive delegation copy; commit pending.
T3 | S4 | Nan1 implementation, independent verification | pending | context/result links and closed/read-only/empty states; commit pending.
T4 | S5 | Nan1 implementation, independent verification | pending | scoped person filter and recognition links, separate period semantics; commit pending.
T5 | S6 | Nan1 verification panel + required native verifier when applicable | pending | isolated full regression and Ego Lite visual journey; proof pending.

## Log
L1. Original user request, verbatim:
megustaria que orquestes otro panel de gentle-shell con herdr en este panele debe usar el perfil de Nan1 el cual usa los modelos de nan deepseek flash y glm, la idea es que delegues las tareas a este agente y haga tambien sus revisiones y ejecute las skills de revision de diseño, la idea es ahorrar los tokens de gpt y usar los de Nan, planifica las tareas y orquestacion hacia el otro agente puedes usar mas de uno igual.
te paso la respuespuesta detallada de la sesion anterior  Propongo integrarlas como un mismo flujo de trabajo, no juntar todos
 los formularios en una pantalla:

 Ítems y plantillas del cargo → asignaciones individuales → resultado
 personal → felicitaciones y reclamos.

 Lo que encontré

 - El Delegado no tiene el enlace de Asignaciones en su navegación
   real: se agregó en una subnavegación que ninguna página utiliza.
 - Algunos botones “Metas” pierden el funcionario y período
   seleccionados.
 - Felicitaciones y reclamos solo permite buscar texto; todavía no
   filtra por funcionario.
 - “Copiar plantilla” afecta a toda la delegación, aunque aparece
   dentro de la ficha de una persona. Hay que explicitarlo.

 Plan por partes pequeñas

 ### 1. Corregir los accesos reales

 Incorporar en la navegación existente:
 - Ítems y plantillas: catálogo y exigencias de referencia del cargo.
 - Asignaciones individuales: cantidad y ponderación de cada
   funcionario.
 - Felicitaciones y reclamos: registros y ajustes personales.

 Verificación: ingresar como Delegado y Administrador y comprobar los
 enlaces desde páginas reales, no renderizando una plantilla aislada.

 ### 2. Conectar plantillas con asignaciones

 Desde Ítems y Metas, ofrecer “Ver asignaciones de este cargo”. Desde
 la asignación, permitir volver a su plantilla.

 Mantener clara la separación:
 - Editar la plantilla no sobrescribe asignaciones personales.
 - Editar una asignación no cambia a sus compañeros.
 - Renombrar la copia masiva para indicar su alcance: “Completar
   asignaciones faltantes de esta delegación”.
 - Corregir su confirmación para contar funcionarios, no filas de
   metas.

 Verificación: navegación entre ambas vistas y ausencia de cambios
 involuntarios en otras personas.

 ### 3. Conservar el contexto y conectar el resultado

 Mantener delegación, funcionario y período al cambiar de vista.

 - El cargo se deriva del funcionario.
 - Cambiar de delegación limpia selecciones incompatibles.
 - Desde el detalle personal del Delegado, abrir la asignación
   exacta.
 - Desde la asignación, volver al resultado correspondiente.
 - Para el Administrador, enlazar al resumen nominal autorizado; no a
   una ruta exclusiva del Delegado.

 Verificación: enlaces correctos, períodos cerrados en solo lectura y
 ningún salto silencioso al primer funcionario.

 ### 4. Integrar felicitaciones y reclamos

 Agregar el filtro por funcionario dentro del alcance autorizado y
 conservarlo al buscar o paginar.

 Desde la asignación o resultado:
 - Ver felicitaciones y reclamos de esta persona.
 - Registrar, solo para quien ya tiene permiso.
 - Ver metas de referencia de reconocimientos.

 Importante: el período de evaluación admite fechas arbitrarias; las
 metas y alertas de reconocimientos usan trimestres calendario. Se
 mostrarán diferenciados, sin convertir uno en otro silenciosamente.

 Se conservan +10/−30, límite 0–120, respaldos privados y permisos
 actuales. El filtro personal no cambia por sí mismo quién puede
 consultar registros.

 ### 5. Validar el recorrido completo en Ego Lite

 Probar:

 Plantilla → funcionario → asignación → resultado → reconocimientos →
 regreso, manteniendo el contexto.

 Incluir:
 - Dos compañeros con cantidades y avances distintos.
 - Asignación inexistente.
 - Período cerrado.
 - Acceso a otra delegación rechazado.
 - CSS, navegación y formularios.

 Cada parte tendrá su propio diff, pruebas y commit revisable. Por
 ahora solo planifiqué; no modifiqué archivos.

L2. Implementation authorization, verbatim: «ya abri dos paneles con gentle-shell y perfil Nan1, soluciona lo de git procede con el plan».
L3. Parent observed Herdr panels wB:p5 and wB:p6 idle, both initially cwd SGR-main; parent wB:p2. Candidate worktree was clean at base44dc1d; main d9c7530 untouched, root untracked data/ and .worktrees/ preserved. Created feature branch non-destructively in the existing candidate worktree. No merge/reset/clean/rebase, shared database change or publishing authorized. Panels currently doing read-only handshake, not implementation.
L5. User selected delivery_strategy=auto-chain, chain_strategy=feature-branch-chain through the interactive delivery question; local integration branch is the tracker, with reviewable dependent units. This grants no publication/merge. Implementer session01a1e54d-c3e5-73fc-b749-f03f09088004 (wB:p5), verifier session01a1e55c-5585-7701-84a9-1f11b7bd76ae (wB:p6), both runtime PI_PROVIDER=nan / PI_MODEL=deepseek-v4-flash. Native/subagent models remain unverified; do not launch unknown-model review. Runner: Python3.12/Django6.1, PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 DJANGO_MAIL_MODE=console. Historical stale task row in previous feature is informational and outside this task. Historical Engram outage is not current evidence: parent successfully saved mirror2195. T0 done, T1 started; parent authorizes implementer to refresh exact full mirror2195 from the task file before source writes and relay complete acknowledgement.
L4. Execution policy: only one source writer at a time, independent reviewer read-only; hand off exact task/spec references and narrow repository-relative allowed edit surfaces. RED per requested rule and regression for touched shared behavior; applicable differential check, focused/full suite with isolated data. Maximum one bounded correction cycle per unit; stop on unresolved failure/exhaustion. No autonomous extra agents or model switches. RDD remains on; native assessment/consent/authority is not replaced by panel review. Forecast ~600–1000 authored changed lines, provisional only; reviewable commits ~400-line advisory slices, no artificial test omission. Delivery topology decision required before oversized commits; no PR/push/merge permission inferred. Existing Spanish UI/docs convention retained. Main drift and scope must be evaluated before implementation, not blindly merged.
L6. T1 paused on host approval for rm -rf of .venv/navdiff-t1, outside allowed surfaces and with unproven ownership. Human explicitly chose «Denegar y continuar sin borrar — recomendado». Parent relayed Deny once after inspecting the live UI; no deletion authorized. Safe differential scratch surface added only as a unique mktemp -d .venv/navdiff-t1.XXXXXX directory inside target, without deleting or reusing any existing path; no guard bypass or budget reset. T1 remains in_progress, no independent proof or completion claimed. Implementer to refresh full mirror2195 on return.
L6. T1 (S2) implementer evidence, session01a1e54d (Nan1, nan/deepseek-v4-flash, inline, no child agents): realnav verification showed Delegado sidebar missing the assignments destination (only present in the unused delegado_subnav.html, rendered by one isolated-template test) and felicitaciones entering as an orphan group outside the categorised nav; Administrador already had all three. RED 8tests 4failures+1error EXIT1 (missing/renamed destination, KeyError on absent href). Change: delegado_destinos.html adds "Asignaciones individuales" (indicadores:asignaciones, aria-current) in Equipo & Metas plus a Reconocimientos group carrying "Felicitaciones y reclamos" with aria-current; nav_delegado.html drops the duplicated orphan link; nav_administrador.html unifies the label to "Asignaciones individuales" (same href); one pinned assertion in indicadores/tests/test_asignaciones_ui.py updated for that deliberate label. Differentials vs base by rendering the real pages: Delegado 9→10 links (only the new href added, order of the rest preserved), Administrador 17→17 (label only), Funcionario unchanged and still without the metas destinations. GREEN cuentas+indicadores navegacion_integracion 8tests OK 0.989s EXIT0; regression batch 55tests OK 7.493s EXIT0 (marca_navegacion, navegacion organizacion, acceso, asignaciones_ui, items_metas_panel); Django check 0 issues. CSS note for parent: static/agenda/*.css has no [aria-current="page"] rule and is outside T1 surfaces, so the active marker is semantic only until a CSS unit adds the visual hook. T1 left uncommitted for independent review; no T2 work started.
