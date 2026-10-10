# Mi cuenta: perfil propio y contraseña

## Objetivo y autorización
Implementar «Mi cuenta» en `sgr_nuevo`, confirmado por el usuario, para Administrador, Funcionario, Delegado y Coordinador. Consultar el perfil propio sin editarlo y cambiar la contraseña indicando la actual. Conservar la sesión actual e invalidar las otras en su siguiente petición.

## Alcance y límites
- Rutas sin identificador de usuario; identidad exclusivamente de la sesión autenticada.
- Nunca modificar rol, delegación, cargo, estado o privilegios desde esta pantalla.
- Preservar CRUD administrativo, otras aplicaciones, bases locales y `.atl/`.
- Validación visual, automatización de integración y seguridad de producción quedan fuera.
- Sin push, PR ni merge autorizados.

## Plan de entrega
Una unidad coherente con comportamiento, pruebas y documentación: estrategia `single-pr`, sin crear una PR. Pronóstico: 404–556 líneas añadidas y eliminadas. El exceso respecto de 400 es orientativo: conservar cobertura y claridad, sin comprimir ni dividir artificialmente la conducta.
Rama existente: `feature/cuentas`. Base de esta unidad: `4e96b415fc4b2c8b63bddfc76cd5f655c3934a5b`.

## Tareas
- [x] MC1: implementar perfil propio y cambio seguro de contraseña, pruebas y documentación; cerrar con commit convencional local.

Ruta MC1: delegada directa; lectura preparatoria y cambios en varios archivos no triviales requieren un único escritor.

## Criterios y comprobaciones
- Probar acceso para los cuatro roles, identidad propia, protección de campos y métodos/CSRF.
- Probar contraseña actual incorrecta, confirmación, validadores y ausencia de cambios ante errores.
- Probar continuidad/rotación de la sesión actual y rechazo de sesiones anteriores.
- Aplicar RED → GREEN → REFACTOR observado con `venv/Scripts/python.exe manage.py test cuentas.tests.test_mi_cuenta --verbosity 1`.
- Ejecutar pruebas de acceso/revocación/CRUD y suite completa, `check`, `makemigrations --check --dry-run` y `git diff --check`.
- Usar `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`; no abrir ni alterar bases de demostración.
- RDD: on por preferencia global. Evaluar el diff y seguir únicamente continuaciones nativas; consentimiento por candidato separado.

## Evidencia y estado
Implementación y documentación completadas por un escritor acotado. CodeGraph no tiene índice; no se inicializó.
RED observado: 16 pruebas, 55 fallos de aserción, cero errores. GREEN final: 17 pruebas nuevas aprobadas; comprobación independiente del padre: las mismas 17 aprobadas.
Regresión de acceso/revocación/CRUD: 88 aprobadas. Suite completa: 219 aprobadas. `check`: sin incidencias. `makemigrations --check --dry-run`: sin cambios. `git diff --check`: aprobado. Todas las comprobaciones Django utilizaron SQLite en memoria.
Cambios de implementación y documentación: 480 adiciones y 7 eliminaciones (487 líneas). No se comprimió ni omitió cobertura para reducir el presupuesto orientativo.
Commit de unidad: `3d652e378c4a8c74d085bdb2f886b03b8a134ef9` (`feat(cuentas): add own profile and secure password change`), 521 adiciones y 7 eliminaciones incluyendo este registro.
Evaluación nativa inicial: high/unassessable por archivos nuevos sin selección explícita. Evaluación con exclusión declarada de `.atl/`: medium, `review_due=true`, `slice_budget_reached`, 528 líneas. STATUS comprometido sin START ni consentimiento pidió `external.select_intended_untracked`, operación no disponible en este runtime. Revisión pendiente/no aprobada; no se inventó invocación ni selección.
Verificador independiente: 17 pruebas nuevas aprobadas, `check` sin incidencias, sin defectos graves confirmados. No constituye aprobación nativa ni prueba de concurrencia multiproceso.
Espejo Engram: pendiente; escritura rechazada por `ambiguous_project`. No se afirma persistencia exitosa.
Prueba visual, otros motores de base de datos y revisión nativa: pendientes; no se afirma aprobación de producción.

## Próximo paso
Validar visualmente en navegador como siguiente unidad autorizable. La revisión nativa sigue pendiente hasta disponer de la operación requerida. No publicar en remoto.
