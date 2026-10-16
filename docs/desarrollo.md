# Desarrollo en equipo

Comenzar por [README](../README.md) para elegir una base segura y por [arquitectura](arquitectura.md) para datos, roles y límites. No deducir operaciones de las carpetas o menús pendientes.

## Propiedad y unidad de trabajo

Asignar responsables antes de implementar: Organización (Delegacion/Cargo), Cuentas (identidad), Indicadores (Item/Periodo/Meta), revisión compartida de settings/URLs/contratos y pruebas/integración siguen por asignar. Joaquín creó la estructura inicial, no asume todos los módulos.

Para cada tarea basta registrar responsable, resultado y exclusiones, contrato de datos/permisos/rutas, dependencias, archivos, aceptación y evidencia con comando y salida. Explicitar acuerdos pendientes del profesor y revisor de archivos compartidos. No hace falta copiar otra plantilla: mantener una sola descripción de la tarea y su evidencia.

Entregar comportamiento con sus pruebas y documentación en una unidad revisable. Cuando haya pruebas deterministas aplicables, observar RED antes de implementar y GREEN después, preservando comportamientos anteriores; un error del ejecutor no es RED. Documentación pasiva no necesita un RED artificial. No declarar ejecutado lo planificado ni convertir una cifra histórica en evidencia nueva. Consultar el [plan](plan-pruebas.md) y las [fichas académicas](fichas-pruebas-cuentas.md).

Settings y URLs raíz requieren revisión compartida; cada aplicación propone rutas con namespace propio. No conectar menús a operaciones ficticias. Trabajar en ramas separadas y acordar quién revisa e integra cada entrega; no publicar ni integrar cambios ajenos sin coordinación. No publicar claves, bases, entornos, cachés ni DOCX. Los Markdown son la fuente versionable. La [plantilla de PR](../.github/pull_request_template.md) acompaña la entrega cuando corresponda, no exige abrir un PR en esta tarea.

## Integrar Cuentas sin duplicar sus invariantes

Cuentas posee Usuario y sus migraciones; Organización posee Delegacion y Cargo. Otras aplicaciones declaran FK con `settings.AUTH_USER_MODEL` y consultan con `get_user_model()`, no importan directamente Usuario en sus modelos. Referenciar catálogos con cadenas como `"organizacion.Delegacion"` y `"organizacion.Cargo"`; definir explícitamente la política de eliminación de cada nueva relación. Consultar identidad no concede permiso para operar.

`cuentas.contratos` es la fuente compartida, independiente de formularios, vistas y modelos:

- `CAMPOS_USUARIO`: `email`, `first_name`, `last_name`, `rol`, `delegacion`, `cargo`, `is_active`, en ese orden.
- `CAMPOS_ESTADO`: los anteriores más `password`, `version_sesion`, `is_staff`, `is_superuser`. No es una lista editable ni información para exponer al cliente.
- `estado_usuario(usuario)` captura una tupla; usa `delegacion_id` y `cargo_id` sin cargar catálogos. Capturar **antes** de modificar la instancia y conservar para editar. Los nombres en formularios siguen disponibles por compatibilidad, pero importar el contrato desde su módulo propietario.

Para mutar, reutilizar `cuentas.servicios`:

| Servicio | Contrato |
|---|---|
| `crear_usuario(actor, datos)` | Devuelve usuario; contraseña obligatoria |
| `editar_usuario(actor, usuario_id, datos, estado_original)` | Devuelve usuario; estado obsoleto produce `ConflictoUsuario`; recargar antes de reintentar |
| `eliminar_usuario(actor, usuario_id)` | Sin usuario de retorno; sujeto a protecciones administrativas e históricas |

`datos` contiene todos los campos de `CAMPOS_USUARIO`, relaciones como instancias o `None` y `is_active` booleano real. Solo admite además `contrasena1` y `contrasena2`, coincidentes. En edición, omitir ambas o dejarlas vacías conserva el hash; una nueva se valida contra identidad actualizada y normalizada. No enviar identificador, hash, privilegios, versión ni instantánea como datos editables.

Los servicios exigen actor autenticado, activo y Administrador persistido; no confiar en atributos antiguos o falsificados. No sustituirlos por `save`, gestores, formularios, `update` o SQL directo. Se perderían protecciones de último administrador, referencias y sesiones. Otras aplicaciones necesitan políticas propias, no heredan permiso del CRUD. Mi cuenta tiene un servicio separado para contraseña propia: no reutilizar el guarda exclusivo de Administrador ni ampliar sus campos.

## Migraciones y autenticación

Cada aplicación mantiene sus modelos y migraciones. No copiar tablas, reescribir migraciones compartidas ni editar las de otro propietario sin coordinación. Para nuevas referencias a Usuario revisar `migrations.swappable_dependency(settings.AUTH_USER_MODEL)` y la dependencia generada hacia Organización cuando haya catálogos.

Cadena vigente: `organizacion.0001_initial` sin dependencias; `cuentas.0001_initial` depende de ella y de `auth.0012_alter_user_first_name_max_length`; después `cuentas.0002_usuario_version_sesion` y `cuentas.0003_renombrar_superadmin_administrador`. No cambiar esa cadena para integrar otro módulo. La 0003 convierte solo `Superadmin` en `Administrador`, preservando los demás datos, y es reversible. Una transición autorizada requiere detener procesos y escrituras y usar código compatible en ida y vuelta; no hay compatibilidad simultánea de ambos valores. Su prueba histórica es en memoria, no autorización para migrar bases locales.

Conservar `AUTH_USER_MODEL`, hash de contraseña, validadores, CSRF y revocación existentes. `create_user` rechaza privilegios y banderas ambiguas; `create_superuser` exige rol explícito y ambas banderas técnicas verdaderas, sin inferir Administrador. `REQUIRED_FIELDS` incluye nombres, apellidos y rol; el asistente no solicita FK condicionales de Delegado/Funcionario. Para crear el primer Administrador usar el procedimiento aislado del README, no relajar el contrato.

## Catálogos y demostración

Migrar una base nueva no crea muestras ni usuarios. Administrador y Coordinador funcionan sin catálogos; Delegado exige delegación y Funcionario ambas relaciones. Los formularios consultan querysets actuales y avisan si faltan requisitos sin ocultar roles, aceptar avisos como POST o debilitar validaciones.

En una **base nueva de desarrollo elegida explícitamente**, `preparar_catalogos_demo --confirmar-demo` es optativo y requiere DEBUG. Crea o reutiliza una coincidencia exacta de `Delegación de demostración` y `Cargo de demostración`, sin cuentas ni sobrescrituras. Ante duplicados aborta sin elegir arbitrariamente; revisa ambas muestras antes de escribir y revierte si falla. Si faltan tablas, revisar base y migraciones: no las ejecuta automáticamente. No invocar concurrentemente: los nombres no son únicos. DEBUG no es frontera global de seguridad ni convierte esto en semilla de producción.

Después, un Administrador puede crear cuentas ficticias propias por el CRUD, con contraseñas privadas y asignaciones válidas. No hay fixtures ni comando para reproducir los accesos locales de otra persona. Coordinador sigue sin CRUD de Organización; Delegado/Funcionario tienen inicios pero acciones de negocio pendientes.

## Próximas integraciones

- Cuentas: acordar políticas de autenticación y permisos nuevos, sin eludir servicios.
- Organización: implementar CRUD y reglas de mantenimiento; no presumir nombres únicos.
- Indicadores: acordar e implementar Item, Periodo, Meta y completar configuración.
- Agenda/Actividades: definir alcance y permisos antes de implementar.

Verificar siempre autorización en servidor para actor válido, anónimo y otro rol/delegación; un inicio protegido no acredita autorización por operación. Registrar bloqueos y pendientes sin inventar garantías. El [archivo](archivo/eva2/README-indice.md) conserva contratos extensos y evidencia anterior como contexto, no como instrucciones vigentes.
