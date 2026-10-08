# Cuentas: identidad y relaciones

## Objetivo y autorización

Implementar la identidad acordada en `feature/cuentas`, con código propio, comentarios y documentación en español profesional. Conservar nombres de integración exigidos por Django. El usuario autorizó implementar el contrato y mantener completa la unidad pese a superar la referencia orientativa de tamaño. No se autoriza publicar esta unidad.

## Contrato aprobado

- Usuario personalizado basado en `AbstractUser`, sin nombre de usuario; acceso futuro por correo.
- Correo obligatorio, sin espacios externos, normalizado a minúsculas y único.
- Nombres y apellidos obligatorios; contraseña gestionada mediante hash de Django.
- Un único rol obligatorio: Superadmin, Coordinador, Delegado o Funcionario; sin rol privilegiado implícito.
- Delegado y Funcionario: exactamente una delegación. Roles globales: delegación opcional, sin autoridad derivada de valores nulos.
- Funcionario: exactamente un cargo; opcional para los demás. Cargo no concede permisos.
- Borrado físico únicamente sin referencias protegidas; desactivación alternativa. No se inventan tablas de historial en esta unidad.
- Una cuenta inactiva no debe acceder; revocación de sesiones existentes queda para la unidad de autenticación, sin presentarla como implementada aquí.

## Alcance de la primera unidad

Usuario, gestor, validadores reutilizables, catálogos mínimos Cargo y Delegacion necesarios para las relaciones, migraciones iniciales nuevas y pruebas. No implementar CRUD, pantallas autenticadas ni permisos por operación todavía.

No copiar migraciones ni SQL/colaciones específicos de MySQL del proyecto hermano. No inspeccionar, migrar, borrar ni reiniciar `db.sqlite3`. Separar la nueva identidad en una base de desarrollo nueva y ejecutar pruebas con SQLite en memoria. No ejecutar migraciones sobre datos locales.

## Ruta y entrega

Ruta delegada directa: preparación de escritura y varios archivos no triviales. Un único escritor, con observación RED antes del comportamiento, GREEN después y refactorización conservando las pruebas.
Rama: `feature/cuentas`. Estrategia `exception-ok` para la unidad de identidad elegida por el usuario; previsión 450–650 líneas propias y 100–180 generadas de migraciones. No comprimir ni omitir pruebas para cumplir un límite.
Base de la unidad: `49537a4`. Cada unidad funcional conserva pruebas y documentación en su commit; no hay push ni PR autorizados en esta fase.

## Tareas

- [x] T1 — Implementar identidad y relaciones, aislar la base existente, generar migraciones nuevas y verificar contrato mediante pruebas. Cierre funcional en `bd82e49`; revisión nativa pendiente, sin aprobación.
- [ ] T2 — Adaptar autenticación por correo y revocación de sesiones al nuevo esquema; pendiente de planificación detallada.
- [ ] T3 — Implementar CRUD y autorización por operación con referencias protegidas y pruebas; pendiente de planificación detallada.

## Verificación de T1

- Preparar configuración de aislamiento y pruebas; observar RED de contrato, no un fallo de importación artificial.
- `python manage.py test cuentas organizacion --verbosity 1` para RED y GREEN.
- `python manage.py makemigrations organizacion cuentas` sobre conexión en memoria; revisar las migraciones generadas. No copiar migraciones antiguas.
- `python manage.py check` y `python manage.py makemigrations --check --dry-run`.
- `python manage.py test --verbosity 1`, sin `--keepdb`, con base de pruebas en memoria.
- `git diff --check` limitado a los archivos de la unidad, sin normalizar archivos ajenos.
- Evaluación nativa de riesgo y revisión según consentimiento del candidato. La revisión de la estructura anterior conserva resultado desconocido; no repetir su START ni inferir aprobación.
- Comprobación del padre de al menos un comando reportado; marcar honestamente toda prueba pendiente o no aplicable.

## Progreso y recuperación

- Se conserva `.atl/` sin seguimiento, ajena a esta unidad.
- Python observado 3.12.8; Django instalado 6.1. No se instalan paquetes.
- El código propio usa español; `email`, `password`, `first_name`, `last_name`, `is_active` y los métodos de integración de Django conservan sus identificadores por compatibilidad.
- Copia Engram pendiente por fallo conocido de registro de sesión. Progreso, pruebas y commits se registran en este documento local.
- T1 implementada, verificada y registrada en un commit funcional; la revisión nativa permanece pendiente y no se presenta como aprobada.
- RED observado: 43 pruebas, 38 fallos informativos por modelos ausentes y 5 pruebas públicas aprobadas. Ocho casos adicionales observaron RED antes de implementar.
- Primer intento GREEN: 58 pruebas, cuatro errores de datos de prueba. Corrección acotada de fixtures Unicode; se conserva prueba de rechazo del formato no admitido.
- GREEN final del escritor: 58 pruebas aprobadas en el comando focalizado y en la suite completa; 7 unitarias puras, 46 de modelos/ORM y 5 públicas de integración.
- `python manage.py check`: sin incidencias. `python manage.py makemigrations --check --dry-run`: sin cambios pendientes. Comprobación de formato acotada: sin errores, avisos CRLF solamente.
- Migraciones nuevas: `organizacion.0001_initial` independiente y `cuentas.0001_initial` dependiente de organización y `auth.0012_alter_user_first_name_max_length`; 84 líneas generadas.
- El escritor estimó aproximadamente 839 líneas propias netas; el recuento posterior de Git corrigió esa estimación: 1170 inserciones y 81 eliminaciones en 14 archivos, incluidas 84 líneas generadas de migración y este registro. Son 1089 líneas netas, 1005 excluyendo migraciones y 939 excluyendo también este registro, antes de la actualización final del propio registro. Se mantiene la excepción de unidad coherente autorizada; no se redujeron pruebas para ajustarse a la previsión.
- Base anterior conservada sin lectura ni migraciones; todos los comandos sensibles usaron SQLite en memoria. La nueva base local aún no fue migrada.
- Autenticación de usuarios inactivos por HTTP, revocación de sesiones, CRUD, autorización de negocio e historial: pendientes de unidades siguientes; no se atribuye prueba de esos resultados a T1.
- Padre: `python manage.py test --verbosity 1` sobre conexión y base de pruebas en memoria, 58 pruebas aprobadas y comprobación de sistema sin incidencias.
- Evaluación nativa con exclusión explícita de `.atl/`: riesgo `medium`, motivo `configuration_change`; revisión debida por presupuesto de la unidad. El preflight solicitó `external.select_intended_untracked`; esa captura no está disponible por esta vía. No se ejecutó START para esta unidad ni se concedió consentimiento ni aprobación; revisión nativa pendiente.
- Verificación técnica independiente: 58 pruebas aprobadas y sin discrepancias bloqueantes del contrato implementado. Confirmó campos, normalización, restricciones, guardado parcial, gestores, hash, grafo de migraciones y aislamiento. No es un dictamen nativo de revisión.
- La verificación independiente señaló la estimación de líneas anterior; se corrigió arriba. No se modificó el código tras las pruebas finales.
- Registro funcional local autorizado como unidad de trabajo ODD; publicación remota no autorizada. La comprobación nativa pendiente se conserva como pendiente, sin inventar aprobación.
- Commit funcional: `bd82e49` (`feat(cuentas): add validated user identity and relationships`), en `feature/cuentas`, sin push.
- Evaluación posterior al commit, base `49537a4`, solo cambios confirmados y exclusión explícita de `.atl/`: `medium`, `review_due=true`, `slice_budget_reached`; 14 archivos y 1256 líneas modificadas en ese momento.
- Se ejecutó el STATUS exacto devuelto por esa evaluación. Solicitó nuevamente la captura `external.select_intended_untracked`, no disponible. Se preservó el resultado tipado y no se invocó START ni se inventó una selección o una aprobación.
- `git diff --cached --check` detectó finales CRLF de migraciones generadas. La comprobación con `core.whitespace=cr-at-eol` pasó sin errores; no se reescribieron archivos tras las pruebas.

## Siguiente paso

Recuperar la captura nativa de selección antes de dar por cerrada la revisión. No repetir el START de la estructura anterior ni inventar una continuación. Preparar la unidad de autenticación por correo y revocación de sesiones según T2; el CRUD sigue pendiente. No publicar cambios sin autorización adicional.
