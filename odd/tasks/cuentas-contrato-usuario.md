# Cuentas: contrato de usuario y relaciones

## Objetivo

Documentar las decisiones aprobadas para Usuario y los casos de prueba de EVA 2 antes de crear modelos o migraciones.

## Autorización y límites

- Usuario con acceso por correo y un único rol obligatorio.
- Roles: Superadmin, Coordinador, Delegado y Funcionario.
- Delegado y Funcionario pertenecen a exactamente una delegación; Superadmin y Coordinador tienen alcance global según su rol, no según un valor nulo.
- Cargo obligatorio para Funcionario y opcional para los demás; cargo y rol son conceptos distintos.
- Esta unidad modifica documentación exclusivamente; no implementa autenticación, CRUD, modelos, permisos ni pruebas ejecutables.
- No modifica ni incluye `.atl/`, que ya estaba sin seguimiento al iniciar esta unidad.
- No publica cambios remotos; la publicación de esta unidad requiere autorización separada.

## Ruta y unidad de entrega

Rama: `feature/cuentas`. Ruta: delegada directa, por preparación de escritura y cambios coherentes en tres documentos no triviales.
Una unidad documental, previsión aproximada de 150–250 líneas nuevas/modificadas. Estrategia: `ask-on-risk`.

## Tarea

- [x] T1 — Actualizar diccionario, matriz de permisos y plan de pruebas; comprobar coherencia y registrar un commit documental. Evidencia: `2e5fc04`.

## Aceptación y verificación

- Cada decisión aprobada se diferencia de implementación existente y asuntos todavía abiertos.
- Ninguna asignación vacía concede permisos implícitos; delegación obligatoria en los roles operativos.
- Un usuario tiene 0..1 Cargo y 0..1 Delegación, con obligatoriedad condicionada por rol.
- Pruebas unitarias de reglas separadas de HTTP, persistencia, autenticación y controles de migración.
- No inventar pruebas ejecutadas ni garantías de seguridad que el esqueleto no implementa.
- TDD: excepción documental pasiva, sin comportamiento ejecutable nuevo ni RED significativo. Lectura estructural y `git diff --check` proporcionales.
- Evaluación nativa de riesgo y lectura del padre; una edición documental pasiva no inicia otro ciclo de revisión.

## Progreso

- Base observada: `ad8761e`; rama `feature/cuentas`.
- Estado inicial: `.atl/` sin seguimiento; se conserva sin modificar ni incluir.
- Copia Engram pendiente por fallo conocido de registro de sesión; el documento local es el registro disponible.
- Diccionario, matriz de permisos y plan de pruebas actualizados. Se agregaron 26 casos planificados con identificadores estables; no se ejecutaron como pruebas de negocio.
- Ejecutor: comprobación documental `git diff --check` sin errores; avisos de finales LF/CRLF, sin modificaciones de normalización posteriores.
- Padre: lectura estructural del contrato y repetición de comprobación de formato sin errores.
- Evaluación inicial no evaluable por `.atl/` sin seguimiento; se declaró su exclusión mediante el inventario esperado. Evaluación final: `passive`, `non_executable_only`, `review_due=false`. No se inició revisión ni consentimiento para documentación pasiva.
- Unidad registrada en `2e5fc04` (`docs(cuentas): define user contract and test cases`); 194 líneas añadidas/eliminadas contando la tarea, dentro de la previsión.
- No se modificó código ni se crearon migraciones ni se publicaron cambios. `.atl/` permanece fuera del commit.

## Siguiente paso

Resolver decisiones técnicas de identidad y baja antes de autorizar la implementación de modelos. La publicación de esta rama no fue solicitada en esta unidad.
