# Plan de pruebas y evidencia

Separar pruebas del esqueleto de pruebas de negocio pendientes. No se declara porcentaje de cobertura ni resultados CRUD sin ejecución verificable.

## Esqueleto: contrato inmediato

`cuentas/tests.py` utiliza `SimpleTestCase`: no crea base de pruebas y prohíbe consultas a base de datos por defecto. El cliente Django comprueba integración de rutas, vistas y plantillas, no un navegador ni reglas de modelos.

| Caso | Contrato del esqueleto |
|---|---|
| Reversión `cuentas:login` | `/login/` |
| Portada pública | HTTP 200, plantilla y enlace `/login/` |
| Página de login | HTTP 200, plantilla y navegación pública conectada |
| Aviso de maqueta | Texto “Autenticación no implementada” y formulario deshabilitado |
| Envío de credenciales ficticias | HTTP 405, sin redirección ni cookie de sesión autenticada |

El cliente de pruebas omite comprobación CSRF por defecto: el 405 prueba la restricción de métodos de la vista. En una petición real sin token CSRF, el middleware puede responder 403 antes de llegar a la vista; ninguno de esos resultados autentica al usuario.

## Secuencia de evidencia

Esta secuencia corresponde al trabajo ejecutable del esqueleto; no exige ejecutar pruebas para una edición documental pasiva.

1. Agregar pruebas sin modificar archivos de ejecución (etapa 1).
2. Ejecutar `python manage.py test cuentas --verbosity 1` y conservar el RED real.
3. La sesión principal observa RED antes de autorizar las correcciones de ejecución.
4. Corregir únicamente el esqueleto autorizado en etapa 2.
5. Ejecutar `python manage.py check` y `python manage.py test --verbosity 1` y registrar resultados exactos.

Un error del ejecutor no equivale a RED; si no se pueden ejecutar comandos, registrar el bloqueo. No normalizar archivos después del candidato verificado.

## Matriz de reglas por desarrollar

| Unidad propuesta | Pruebas unitarias de reglas previstas |
|---|---|
| Delegacion y Cargo | Campos requeridos y unicidad que se acuerde |
| Usuario | Coherencia de rol único, delegación y cargo según contrato aprobado; casos detallados abajo |
| Item | Campos requeridos y pertenencia a cargo |
| Periodo | Orden de fechas y política de solapamiento acordada |
| Meta | Objetivo positivo, límites de peso y suma 100 solo al completar |

Las pruebas puras de validación se separarán de integración ORM/DB: unicidad ítem/periodo, referencias y `PROTECT` necesitan evidencia de persistencia. HTTP debe probar formularios, errores, operaciones y permisos aprobados; no se simulará un CRUD para aparentar cobertura.

## Usuario: matriz estable de casos previstos

Todos los casos siguientes están **planificados, no implementados ni ejecutados**. Los identificadores permiten registrar evidencia futura sin confundir aprobación del negocio con cobertura existente.

### Validación unitaria: coherencia de las asignaciones

Estas pruebas ejercitarán reglas sin consultas a base de datos cuando exista un validador separado. No demostrarán restricciones de persistencia ni autorización HTTP.

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-U01 | Uno de los cuatro roles fijos | Aceptar un único rol válido | Planificado |
| USR-U02 | Rol vacío, desconocido o intento de asignar varios | Rechazar; no sustituir por un rol privilegiado | Planificado |
| USR-U03 | Delegado sin delegación / con una delegación | Rechazar / aceptar la asignación | Planificado |
| USR-U04 | Funcionario sin delegación / con una delegación | Rechazar / aceptar si tiene cargo | Planificado |
| USR-U05 | Funcionario sin cargo / con un cargo | Rechazar / aceptar si tiene delegación | Planificado |
| USR-U06 | Superadmin, Coordinador o Delegado sin cargo | Aceptar; el cargo es opcional | Planificado |
| USR-U07 | Superadmin o Coordinador con o sin delegación | Aceptar; no deducir permisos de ese valor | Planificado |
| USR-U08 | Intento de asignar varias delegaciones o cargos a un usuario | Rechazar en el contrato de entrada; cardinalidad máxima 1 | Planificado |

### Integración ORM y base de datos

Estos casos requieren la identidad definitiva y persistencia real. La obligatoriedad condicionada debe verificarse en la capa que finalmente la aplique; no se supone que toda regla tendrá una restricción SQL.

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-D01 | Guardar correo ausente o duplicado exacto | Rechazar según el contrato; comprobar unicidad persistida | Planificado |
| USR-D02 | Correos que solo difieren en mayúsculas/minúsculas | Resultado pendiente de política de normalización y duplicados | Planificado; decisión pendiente |
| USR-D03 | Persistir rol ausente o incoherencia de delegación/cargo | Rechazar por la capa de validación definida; comprobar obligatoriedad y límites de sus garantías | Planificado |
| USR-D04 | Guardar referencias válidas e inexistentes a Cargo/Delegacion | Conservar las válidas; impedir referencias inexistentes mediante FK | Planificado |
| USR-D05 | Varios usuarios comparten un Cargo o una Delegacion | Permitir muchos usuarios por referencia sin convertirla en relación uno a uno | Planificado |
| USR-D06 | Establecer contraseña y recuperar la identidad persistida | No guardar texto plano; hash verificable con el mecanismo de Django | Planificado |
| USR-D07 | Guardar nombres y apellidos vacíos o en límites de longitud | Resultado pendiente de longitudes y obligatoriedad acordadas | Planificado; decisión pendiente |
| USR-D08 | Borrar Cargo/Delegacion referenciados o desactivar Usuario | Resultado pendiente de protección, historial y reglas de baja | Planificado; decisión pendiente |

### Integración de autenticación y HTTP

| ID | Caso | Resultado esperado | Estado |
|---|---|---|---|
| USR-A01 | Correo y contraseña válidos de un usuario activo | Autenticar por correo cuando se implemente el login | Planificado |
| USR-A02 | Credenciales válidas de un usuario inactivo | Denegar autenticación; no crear una sesión autenticada | Planificado |
| USR-A03 | Contraseña incorrecta o correo desconocido | Denegar autenticación | Planificado |
| USR-A04 | Desactivar o cambiar asignaciones con una sesión abierta | Resultado pendiente de política de revocación de sesiones | Planificado; decisión pendiente |

### Autorización: casos negativos y límites

La política podrá probarse con unidades puras si se separa de HTTP; el acceso efectivo a rutas u operaciones requerirá integración HTTP. Ningún caso demuestra seguridad antes de existir controles en servidor.

| ID | Caso | Resultado esperado | Nivel previsto | Estado |
|---|---|---|---|---|
| USR-P01 | Delegado/Funcionario intenta operar sobre otra delegación | Denegar, incluso con identificadores manipulados | Política unitaria e integración HTTP | Planificado |
| USR-P02 | Usuario anónimo intenta una operación protegida | Impedir acceso; respuesta concreta según contrato HTTP futuro | Integración HTTP | Planificado |
| USR-P03 | Superadmin/Coordinador sin delegación intenta una operación no permitida a su rol | Denegar; el valor vacío y el alcance global no conceden la operación | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P04 | Usuario intenta una operación permitida a su rol y ámbito | Permitir solo tras confirmar el permiso concreto | Política unitaria e integración HTTP | Planificado; matriz pendiente |
| USR-P05 | Cambiar el rol de menú en sesión sin cambiar la identidad autorizada | No ampliar permisos en servidor | Integración HTTP | Planificado |
| USR-P06 | Identidad con `is_staff` o `is_superuser`, sin permiso de producto | Denegar según política técnica propuesta, si se aprueba | Política unitaria e integración HTTP | Planificado; política no aprobada |

### Controles de transición pendientes

Antes de implementar se debe definir el alta del primer administrador, la conservación de referencias históricas al cambiar asignaciones y el tratamiento de los datos actuales de SQLite sin asumir un reinicio. Los controles de migración y sus resultados esperados se añadirán cuando exista un diseño confirmado; no se reutilizan migraciones del proyecto hermano como evidencia.

## Verificación documental de esta unidad

La actualización del contrato es una excepción TDD documental pasiva: no introduce comportamiento ejecutable ni tiene un RED significativo. Corresponden lectura de coherencia y `git diff --check -- docs/diccionario-datos.md docs/roles-permisos.md docs/plan-pruebas.md`, no pruebas ni compilación.

Las cinco pruebas del esqueleto tienen un resultado aprobado histórico; esta unidad no las vuelve a ejecutar. Ese antecedente solo cubre el esqueleto con login deshabilitado, no la identidad personalizada, las reglas de Usuario ni los permisos de negocio.

## Registro de cada ejecución

Anotar comando, entorno, fecha, salida resumida exacta, código de salida y casos pendientes. “Planificado”, “bloqueado” y “ejecutado” no son intercambiables. Las pruebas de negocio siguen planificadas.
