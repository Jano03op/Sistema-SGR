# Ajuste de metas por ausencias
Rama: `feature/modulo-ausencias`. Referencia: PI-15 (#15).

## Specs
- S1. «ahora revisemos feature/modulo-ausencias y completemos lo que falta».
- S2. «Ajuste automático según el issue #15»: la ausencia autorizada reduce la meta del funcionario afectado y se refleja en el semáforo; no afecta a compañeros ni cuentan las no autorizadas.
- S3. «Por días hábiles (recomendado)»: redondear hacia arriba la meta original × días disponibles / días hábiles del trimestre. Lunes a viernes, sin descontar festivos sin calendario oficial. Solo la intersección con el trimestre.
- S4. «Aprobación explícita (recomendado)»: el delegado registra y autoriza en una acción separada; registros anteriores sin confirmación y pendientes no ajustan.

## Tasks
- T1 | S1 | Compatibilizar el registro de ausencias con `main` y preservar migraciones | bloqueado por cuota del subagente
- T2 | S4 | Implementar autorización explícita con alcance de delegación | pendiente
- T3 | S2–S3 | Aplicar prorrateo individual al semáforo y verificar los criterios de PI-15 | pendiente

## Log
- L1. «ahora revisemos feature/modulo-ausencias y completemos lo que falta».
- L2. Selecciones: «Ajuste automático según el issue #15», «Por días hábiles (recomendado)», «Aprobación explícita (recomendado)».
- L3. Simulación con `main` 50eab07 y rama ed5c38f: conflictos en cuatro archivos; `main` local no se modificó.
- L4. El explorador y el escritor no iniciaron por cuota; no se aplicó ninguna resolución.
- L5. Línea base en SQLite aislada (`python manage.py test cuentas.tests.test_ausencias --noinput`): salida 1; las 10 pruebas fallaron en `setUp` porque el validador rechaza la contraseña ficticia de los datos de prueba por ser demasiado común. No se llegó a comprobar el comportamiento de ausencias.
- L6. Se ajustaron únicamente los datos de prueba: contraseña ficticia compatible con la validación y método correcto de creación del superusuario. `git diff --check` sin errores. La ejecución posterior mostró cuatro pruebas aprobadas antes de agotar 25 segundos; la suite no quedó validada.
- L7. «sigue». Ejecución completa: 8 de 10 pruebas pasaron. La validación de la selección ya rechazaba funcionarios fuera del catálogo; la prueba esperaba otro mensaje. El motivo «Otro» mostraba dos errores por validarse tanto en el formulario como en el modelo.
- L8. Se conservó el filtro del catálogo y la validación del modelo, y se eliminó el mensaje duplicado. Job-14 se detuvo en `git diff --check` por una línea vacía nueva al final del formulario; se corrigió y se inició la validación aislada en job-15.
- L9. Job-15 terminó con salida 0: diez pruebas de ausencias aprobadas en SQLite aislada, `git diff --check` sin errores.
