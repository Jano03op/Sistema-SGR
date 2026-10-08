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

- [ ] E1 — Extraer el contrato compartido a `cuentas/contratos.py`, manteniendo las reglas y eliminando la importación de formularios desde servicios. Pruebas del contrato y de regresión.
- [ ] E2 — Preparación opcional de catálogos de demo, advertencias de requisitos en Cuentas, pruebas de instalación vacía/preparada y documentación de integración para el equipo.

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
