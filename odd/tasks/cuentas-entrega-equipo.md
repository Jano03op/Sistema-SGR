# Cuentas preparada para el equipo

## Objetivo

Eliminar la dependencia de los servicios respecto de los formularios y permitir que el equipo pruebe todos los roles desde una instalación nueva, con preparación explícita de catálogos de demostración y un contrato de integración claro.

## Alcance autorizado y límites

El usuario autorizó corregir el sobreacoplamiento y preparar Cuentas para que los compañeros continúen las otras aplicaciones. Conservar la identidad, el CRUD, las protecciones administrativas y las asignaciones obligatorias. No desarrollar el CRUD de Organización ni operaciones nuevas de Coordinador, Delegado o Funcionario.

No ejecutar migraciones, preparar datos ni crear cuentas sobre bases locales. No modificar migraciones existentes, reglas de unicidad de catálogos, `.atl/` ni datos personales. No publicar cambios. Las revisiones pendientes se conservan sin atribuir aprobación.

## Ruta y entrega

- Base: `f7af744`, rama `feature/cuentas`.
- Ruta delegada directa en ambas tareas: preparación de escritura y varios archivos no triviales; un único escritor.
- Estrategia heredada de la decisión del usuario: cadena en `feature/cuentas` (`feature-branch-chain`), sin push ni PR. E1 y E2 son unidades de comportamiento distintas, con sus pruebas y documentación, no separaciones por tipo de archivo.
- Previsión orientativa: E1, 60–150 líneas; E2, 300–550 líneas propias. No omitir cobertura, comprimir ni dividir artificialmente una unidad para cumplir un contador.
- Espejo Engram bajo `odd/cuentas-entrega-equipo/tasks`; leer ambas copias y mantenerlas sincronizadas.

## Tareas

- [x] E1 — Extraer el contrato compartido a `cuentas/contratos.py`, manteniendo las reglas y eliminando la importación de formularios desde servicios. Pruebas del contrato y de regresión. Cierre funcional en `b3f5da4`; revisión pendiente.
- [x] E2 — Preparación opcional de catálogos de demo, advertencias de requisitos en Cuentas, pruebas de instalación vacía/preparada y documentación de integración para el equipo. Cierre funcional en `1beb8d3`; revisión pendiente.

## Aceptación

E1: los servicios no importan formularios; el contrato compartido no depende de vistas ni formularios; listas de campos y detección de cambios conservan su comportamiento.

E2: comando explícito de demostración en Organización, sin crear usuarios, con confirmación obligatoria y bloqueo fuera de DEBUG. Una ejecución repetida no duplica ni sobrescribe datos; nombres duplicados existentes producen un error claro y rollback, sin presumir que son únicos. Ejecución concurrente no se promete. Administrador y Coordinador siguen utilizables sin catálogos; se informa qué falta para Delegado y Funcionario y se conserva la validación del servidor.

Documentar relaciones mediante `settings.AUTH_USER_MODEL`, propiedad de modelos/migraciones, servicios de Cuentas, preparación local y límites de permisos. No declarar auditoría, otros módulos ni producción implementados.

## Verificación

- Política test-first del orquestador: observar RED de pruebas deterministas nuevas antes del cambio funcional; GREEN y refactorización proporcional.
- Todas las pruebas y comprobaciones Django con `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`; sin `--keepdb` ni migraciones o semillas locales.
- E1: `python manage.py test cuentas.test_contratos --verbosity 1` y suite completa.
- E2: `python manage.py test cuentas.test_preparacion_equipo organizacion.test_catalogos_demo --verbosity 1` y suite completa.
- Ambas: `python manage.py check`, `python manage.py makemigrations --check --dry-run` y comprobación de formato acotada. Normalización antes de las comprobaciones finales.
- El padre repite una comprobación reportada antes de entregar y registra riesgo, commits, fallos, límites y estado nativo sin inventar aprobaciones.

## Progreso y siguiente paso

Diagnóstico previo: la demo tiene tablas de delegación y cargo, pero ambas estaban vacías. La validación exige delegación para Delegado y ambos catálogos para Funcionario; las pruebas anteriores usan sus propios datos efímeros. Se verificó el acoplamiento en `cuentas/servicios.py:12`. Iniciar E1 con un escritor acotado.

### E1 — Contrato compartido

- RED: ocho pruebas fallidas por contrato inexistente y dependencia servicios-formularios, sin errores de descubrimiento. GREEN: ocho aprobadas; suite completa de 184 aprobada en 29,936 segundos. `check` sin incidencias, migraciones sin cambios y formato sin errores.
- Dependencias finales: `formularios → contratos ← servicios`. El contrato no importa otros módulos. Se conservaron las 176 pruebas anteriores y las reglas de identidad, autorización, cambio de contraseña y protección administrativa.
- Cinco archivos de unidad, 164 inserciones y diez eliminaciones propias; incluye pruebas y documentación de integración.
- Padre: ocho pruebas del contrato repetidas y aprobadas en memoria. Evaluación aislada `medium`, `under_budget`, seis rutas y 219 líneas incluyendo el seguimiento inicial.
- Commit `b3f5da4` (`refactor(cuentas): decouple shared account contract`), sin push. Evaluación acumulada desde `49537a4`: `medium`, revisión debida por presupuesto, 47 rutas y 4198 líneas. La frontera revisada no avanza.
- STATUS exacto devuelto: requiere `external.select_intended_untracked` para `.atl/`; operación no disponible. Previsión parcial, paso 1 `collect`, motivo `intended_untracked_selection_required`. No se inventó selección ni START. Identidad de preflight `sha256:f290ba22d422f57b03748449a512513cbaac914a4b8dc000c3b281445e8a2992`; árbol `7bba9e63773edcfe3b46e018dead46b4094e3dbb`. No existe aprobación nativa.
- Siguiente paso: E2 con el mismo escritor, sin ejecutar preparación sobre la base local.

### E2 — Preparación e integración

- RED observado: 18 métodos, 20 fallos de aserción en 16 métodos, dos aprobados y cero errores; advertencias y comando todavía ausentes. GREEN: 18 aprobados, sin fallos posteriores ni casos omitidos.
- Comando explícito `preparar_catalogos_demo --confirmar-demo`, limitado a DEBUG: prepara o reutiliza una delegación y un cargo ficticios. No crea cuentas, modifica tablas ni sobrescribe datos; comprueba duplicados antes de escribir y revierte la transacción ante fallos. No promete idempotencia concurrente.
- Formulario: advertencias obtenidas de sus querysets actuales, sin agregar campos POST, ocultar roles ni debilitar las reglas. Se verificó la creación de Administrador y Coordinador con catálogos vacíos y de Delegado y Funcionario por el CRUD tras preparar los catálogos efímeros.
- Regresión: las 184 pruebas anteriores no cambiaron. Suite completa y focalizada por aplicaciones, 202 pruebas aprobadas; ejecución completa de 29,187 segundos. `check` sin incidencias, migraciones sin cambios y formato sin errores. No se modificó código después de las comprobaciones finales.
- Padre: lectura del comando y repetición de las 18 pruebas nuevas, aprobadas en 0,283 segundos sobre memoria. La prueba de rollback observa la primera inserción real y comprueba su desaparición tras fallar la segunda.
- Doce archivos de unidad, 489 inserciones y 14 eliminaciones propias; cero migraciones nuevas. La documentación incluye preparación desde cero, referencias de modelo, propiedad de migraciones y límites de permisos; no declara producción ni módulos pendientes implementados.
- Evaluación aislada preparada: `medium`, revisión debida por presupuesto, 13 rutas y 515 líneas contando el seguimiento. Se mantiene la estrategia ya elegida de cadena en `feature/cuentas`, con esta unidad coherente y sus pruebas.
- No se inspeccionaron ni prepararon bases locales durante E1/E2; el comando solo se ejecutó dentro de pruebas en memoria. MySQL, navegador/servidor, producción y preparación concurrente siguen sin verificar.
- Commit funcional `1beb8d3` (`feat(cuentas): prepare reproducible team onboarding`), sin push. Evaluación acumulada desde `49537a4`: `medium`, revisión debida por presupuesto, 53 rutas y 4704 líneas. La frontera revisada no avanza.
- STATUS exacto solicitado: previsión parcial, paso 1 `collect`, motivo `intended_untracked_selection_required`; solicita la operación no disponible `external.select_intended_untracked` para los dos archivos de `.atl/`. Preflight `sha256:925543217368ba8d4f304035ad853ce9141656f4550a3fff45b37f91921a65de`, árbol `f5949f89f6b592bd80e57e56efe868225e30cde6`. No se inventó selección ni START y la revisión anterior permanece intacta.

### Próximo paso

Para probar manualmente todos los roles, una persona autorizada debe seleccionar la base local de demo y ejecutar `python manage.py preparar_catalogos_demo --confirmar-demo` con DEBUG activo. La herramienta solo prepara datos ficticios, no sustituye el futuro CRUD de Organización. Seguir la guía `docs/integracion-cuentas.md` para la entrega al equipo. Resolver la selección nativa antes de atribuir aprobación; no publicar sin autorización.
