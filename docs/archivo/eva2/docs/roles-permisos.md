# Contrato de roles y permisos

## Responsabilidades de negocio acordadas

Administrador es el nombre de negocio acordado para el rol antes llamado Superadmin. El renombre está implementado en código y dispone de migración reversible; no se ha aplicado a bases locales.

| Rol | Responsabilidades acordadas | Asignación y alcance |
|---|---|---|
| Administrador | Gestiona las cuentas de usuario mediante el CRUD existente, con sus privilegios y protecciones actuales | Delegación y cargo opcionales, cada uno 0..1; alcance global solo para sus operaciones permitidas |
| Coordinador | Crea delegaciones y les asigna un usuario existente como delegado; no crea cuentas | Delegación y cargo opcionales, cada uno 0..1; alcance global solo para sus operaciones permitidas |
| Delegado | Asigna metas e ítems; verifica y reasigna actividades y compromisos | Una delegación obligatoria; cargo opcional, 0..1; actúa únicamente dentro de su delegación |
| Funcionario | Ejecuta las actividades y compromisos asignados y registra avances y evidencias | Una delegación y un cargo obligatorios; actúa sobre lo asignado dentro de su delegación |

Cada usuario tiene exactamente un rol fijo y obligatorio. No existe un catálogo editable de roles ni asignaciones temporales. Cargo es un maestro de puestos laborales utilizado para organizar ítems: no sustituye el rol ni añade permisos. Una delegación vacía no concede acceso global y no existe una jerarquía automática de permisos entre roles.

“Asigna” no significa crear, editar o eliminar metas e ítems. La gestión de cuentas conserva los límites del CRUD existente: no concede autoridad irrestricta para cambiar cualquier rol, modificar banderas técnicas o eliminar cualquier usuario. Ocultar un menú no autoriza ni protege una ruta.

## Estado de implementación

| Área | Estado actual |
|---|---|
| Nombre Administrador | Implementado en código y esquema mediante `cuentas.0003_renombrar_superadmin_administrador`, disponible pero no aplicada a bases locales. Valor vigente `Administrador`; auxiliares `es_administrador` y `exigir_administrador` |
| Acceso básico, navegación e identidad | Implementados; la navegación usa `request.user.rol` y los inicios distinguen el CRUD de usuarios disponible para Administrador de las demás acciones no implementadas |
| CRUD de cuentas de usuario | Implementado exclusivamente para Administrador activo, reconocido por el valor vigente `Administrador`, sin ampliar permisos |
| Mi cuenta | Perfil propio de consulta y cambio de contraseña con contraseña actual para los cuatro roles activos; sin edición de identidad ni privilegios |
| Gestión de delegaciones y asignación de delegado por Coordinador | No implementada; el acuerdo confirma creación y asignación, no un CRUD completo de delegaciones |
| Asignación de metas e ítems y verificación/reasignación por Delegado | No implementadas |
| Ejecución y registro de avances y evidencias por Funcionario | No implementados |

El backend solo acepta `Administrador`; `Superadmin` es un valor heredado transformado exclusivamente en la migración de datos. La prueba de ida y vuelta verifica conservación en SQLite en memoria, no en MySQL. Una transición posterior autorizada exige detener procesos y escrituras: los procesos antiguos no son compatibles con el nuevo valor. Solo usuarios tiene permisos operativos implementados; los ámbitos de los demás módulos siguen pendientes de aplicación.

Actividades, compromisos y evidencias quedan diferidos más allá de EVA 2. Documentar sus responsabilidades no autoriza implementarlos ahora ni da por aprobado un flujo final de aprobación.

## Permisos y reglas pendientes de confirmar

- Permisos de catálogos y cargos, creación/edición/eliminación de metas e ítems, configuración de periodos, administración de auditoría y consulta de agregados e indicadores. No se conceden por inferencia a ningún rol.
- Si el usuario elegido por Coordinador debe tener previamente el rol Delegado y si debe existir un único delegado por delegación. El acuerdo exige una cuenta existente, pero no fija estas reglas.
- Límites de consulta y efectos de cambiar rol, delegación o cargo, incluida auditoría. La revocación por desactivación ya pertenece al acceso básico; no se extiende a cambios de asignación sin una política aprobada.

## Política técnica implementada para usuarios

`es_administrador` y `exigir_administrador` exigen autenticación, vigencia y el valor de rol `Administrador` para reconocer al Administrador del producto. `is_staff`, `is_superuser` y `create_superuser` pertenecen a Django y no equivalen al rol de negocio Administrador. Cargo, delegación y tokens de rol en sesión tampoco conceden autoridad. La primera cuenta se prepara fuera del CRUD mediante el procedimiento del README.

Los guardas HTTP preceden a la consulta del objetivo y a la selección del método permitido. Anónimos y sesiones revocadas se redirigen al acceso; otros roles reciben 403. Cada servicio mutante revalida el actor persistido, sin confiar en una instancia antigua o con rol falsificado.

La propia cuenta de Administrador no puede desactivarse ni eliminarse. El último Administrador activo no puede eliminarse, desactivarse ni cambiar de rol; uno inactivo no cuenta como reemplazo. El cambio de rol propio con reemplazo conduce al inicio, no al listado exclusivo. La edición no modifica privilegios técnicos. Estas protecciones se conservan con el valor vigente `Administrador`.

Guardas y mutaciones comparten transacción. En SQLite, una actualización neutra adquiere el bloqueo de escritor antes de leer las condiciones; `select_for_update` no aporta bloqueos de fila allí. En motores que soportan bloqueos de fila se adquieren en orden común, pero no se declara verificación de esos motores. Un conflicto se rechaza sin reintento y no deja cambios parciales.

## Cuenta propia: permiso independiente del CRUD

Administrador, Coordinador, Delegado y Funcionario pueden consultar su perfil y cambiar su propia contraseña. Las rutas `cuentas:mi_cuenta` (GET) y `cuentas:cambiar_contrasena` (POST con CSRF) no aceptan identificadores de usuario. Cargo, delegación y banderas técnicas no amplían este permiso.

La contraseña actual es obligatoria; la nueva debe coincidir con su confirmación y superar los validadores de Django. Se conservan todos sus espacios. El formulario rechaza campos adicionales: no se editan correo, nombres, rol, delegación, cargo, estado, grupos ni privilegios.

El servicio serializa únicamente la escritura propia y vuelve a leer el actor persistido. Antes de guardar solo `password`, comprueba vigencia, hash de sesión y contraseña actual, y valida la nueva contra esa identidad. No reutiliza el guarda exclusivo de Administrador ni confía en atributos modificados de una instancia antigua. Un hash obsoleto o un bloqueo devuelve conflicto sin reintento; una cuenta inactiva o inexistente no queda autorizada.

La sesión actual se conserva con clave rotada; otras sesiones y cookies capturadas antes del cambio se rechazan en su siguiente petición. No se modifica `version_sesion` ni se cancelan peticiones en curso. Los guardas HTTP existentes limpian sesiones inválidas y redirigen al acceso. El permiso no incluye restablecimiento por correo ni edición administrativa.

## Verificación y límites

Para cada permiso aprobado, probar acceso autorizado, anónimo y de otro rol o delegación en servidor. La interfaz puede reflejar permisos, pero la autorización debe verificarse en la operación. El inicio protegido no demuestra autorización de negocio.

El acceso básico autentica por correo, deniega cuentas inactivas y revoca sus sesiones incluso tras reactivarlas. Un rol falsificado en sesión no cambia el menú ni la identidad; las banderas técnicas tampoco seleccionan otra pantalla. La salida y las escrituras de usuarios exigen POST y CSRF.

Expiración, límites de intentos y recordar sesión siguen sin adoptar; no es un acceso listo para producción. La revisión nativa permanece pendiente. Los casos y sus límites están en el [plan de pruebas](../../../plan-pruebas.md).
