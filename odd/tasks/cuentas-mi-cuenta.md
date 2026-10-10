# Mi cuenta: perfil propio y contraseña

## Objetivo y autorización
Implementar «Mi cuenta» en `sgr_nuevo`, confirmado por el usuario, para Administrador, Funcionario, Delegado y Coordinador. Consultar el perfil propio sin editarlo y cambiar la contraseña indicando la actual. Conservar la sesión actual e invalidar las otras en su siguiente petición.

## Alcance y límites
- Rutas sin identificador de usuario; identidad exclusivamente de la sesión autenticada.
- Nunca modificar rol, delegación, cargo, estado o privilegios desde esta pantalla.
- Preservar CRUD administrativo, otras aplicaciones, bases locales y `.atl/`.
- Autorización ampliada: completar pruebas visuales y traducir al español los errores y ayudas del formulario propio de contraseña. Automatización de integración y seguridad de producción quedan fuera.
- Sin push, PR ni merge autorizados.

## Plan de entrega
Una unidad coherente con comportamiento, pruebas y documentación: estrategia `single-pr`, sin crear una PR. Pronóstico: 404–556 líneas añadidas y eliminadas. El exceso respecto de 400 es orientativo: conservar cobertura y claridad, sin comprimir ni dividir artificialmente la conducta.
Rama existente: `feature/cuentas`. Base de esta unidad: `4e96b415fc4b2c8b63bddfc76cd5f655c3934a5b`.

## Tareas
- [x] MC1: implementar perfil propio y cambio seguro de contraseña, pruebas y documentación; cerrar con commit convencional local.
- [x] MC2: localizar al español ayudas y errores de contraseña, con pruebas de regresión y commit local.
- [x] MC3: completar en Chrome errores/cambio de contraseña y revocación de sesiones para los cuatro roles; registrar evidencia sin alterar datos existentes.

Ruta MC1: delegada directa; lectura preparatoria y cambios en varios archivos no triviales requieren un único escritor.
Ruta MC2: delegada directa; lectura preparatoria, localización acotada y pruebas requieren un único escritor. Pronóstico adicional: 60–140 líneas, orientativo.
Ruta MC3: verificador delegado; corregir únicamente el arnés temporal para evitar ORM síncrono dentro del bucle de Playwright. Instalación temporal desde PyPI y Chrome existente ya autorizados. No se autoriza modificar código para resolver hallazgos distintos.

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
MC2: traducción mediante contexto `translation.override("es")` nuevo por petición, limitado a las dos vistas propias. Se preservó el idioma global y administrativo. RED de traducción: 20 pruebas, 10 fallos, cero errores. El verificador detectó estado compartido en decoradores reutilizados; RED acotado: 21 pruebas, cuatro fallos, cero errores. Corrección con contextos individuales, sin capas nuevas.
MC2 final: 21 pruebas enfocadas y 223 de suite completa aprobadas; `check`, detección de migraciones y whitespace aprobados. El padre repitió las 21 enfocadas. Cambios fuente/pruebas/documentación: 170 adiciones y 22 eliminaciones, presupuesto orientativo excedido por regresión de concurrencia e indentación necesaria.
MC3: 200 comprobaciones iniciales en Chrome, 50 por rol, cubrieron errores de confirmación/contraseña débil, cambio, rotación, revocación, credenciales nuevas/antiguas y salida. Tras la corrección final: 124 comprobaciones nuevas, 31 por rol, y 64 aserciones de concurrencia en las vistas GET/POST, incluidas excepciones de renderizado. Sin fallos. Variantes de contraseña débil/confirmación conservan evidencia inicial y pruebas automáticas finales; no se repitieron en el último pase visual.
Chrome 154.0.8037.98 y Playwright 1.63.0, perfiles y SQLite en memoria aislados. Captura final inspeccionada: errores y ayudas en español. Pantallas móviles de 390 px sin desbordamiento en el pase completo inicial. Solo errores de consola esperados por fuentes externas bloqueadas; sin errores JavaScript de página.
Procesos, perfiles, entorno y arnés temporales eliminados. Evidencia final no secreta retenida fuera del repositorio en `mc3-final-8a83ef8e7ef64823b51483702fa81f48-evidence`. No se alteraron datos de demostración ni otras aplicaciones.
El bajo contraste del enlace de navegación «Mi cuenta» es un hallazgo visual pendiente, fuera de la corrección autorizada de idioma. Otros motores y revisión nativa siguen pendientes; no se afirma aprobación de producción.
Commit MC2/MC3: `bc57bd3d2dfc804baa0da992120bf3edf3b0acd6` (`fix(cuentas): localize password feedback per request`), con pruebas, documentación y evidencia visual. Evaluación del rango pendiente desde la base: medium, 687 líneas, `slice_budget_reached`; STATUS vuelve a requerir la operación de selección no disponible, sin START ni aprobación.
Espejo Engram recuperado en observación 670; actualización final prevista tras este registro.

## Próximo paso
MC2 y MC3 verificadas y comprometidas localmente. La revisión nativa sigue pendiente hasta disponer de la operación requerida. El contraste puede corregirse con autorización posterior. No publicar en remoto.
