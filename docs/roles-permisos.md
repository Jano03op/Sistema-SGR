# Permisos de usuarios implementados y propuestas restantes

El contrato de identidad y el CRUD de usuarios exclusivo de Superadmin activo están aprobados e implementados. La matriz de los demás recursos sigue siendo una propuesta pendiente de acuerdo y validación. Ocultar un menú no autoriza ni protege una ruta.

## Rol no es Cargo

Superadmin, Coordinador, Delegado y Funcionario son los cuatro roles fijos aprobados. Cada usuario tiene exactamente un rol obligatorio; no existe un catálogo editable de roles ni asignaciones temporales. Cargo es un maestro de puestos laborales utilizado para organizar ítems, distinto del rol de autorización.

## Alcance aprobado, aplicación pendiente

| Rol | Regla de asignación | Límite de autoridad |
|---|---|---|
| Superadmin | Delegación y cargo opcionales, cada uno 0..1 | Alcance global solo en las operaciones permitidas a este rol |
| Coordinador | Delegación y cargo opcionales, cada uno 0..1 | Alcance global solo en las operaciones permitidas a este rol |
| Delegado | Una delegación obligatoria; cargo opcional, 0..1 | Operaciones permitidas dentro de su delegación |
| Funcionario | Una delegación y un cargo obligatorios | Operaciones permitidas dentro de su delegación |

Un campo de delegación vacío no concede acceso global. El cargo no sustituye el rol ni añade permisos. Las reglas de cada operación deben evaluarse explícitamente; un Superadmin del producto no obtiene por ello acceso operativo irrestricto.

## Matriz para discutir

| Recurso u operación | Superadmin | Coordinador | Delegado | Funcionario |
|---|---|---|---|---|
| Delegaciones y cargos | Administrar | Consultar | Consultar ámbito acordado | Consultar ámbito acordado |
| Identidades de usuarios | CRUD implementado con protecciones | Sin acceso al CRUD | Sin acceso al CRUD | Sin acceso al CRUD |
| Ítems | Administrar | Administrar | Consultar ámbito acordado | Consultar ámbito acordado |
| Periodos y metas | Administrar | Configurar | Consultar ámbito acordado | Consultar ámbito acordado |
| Administración de auditoría | Administrar según política pendiente | Pendiente | Pendiente | Pendiente |
| Agregados e indicadores | Pendiente, sin acceso implícito | Supervisar con alcance global dentro de sus permisos | Pendiente | Pendiente |

“Administrar” propone crear, consultar, editar y dar de baja según reglas; no demuestra que esas operaciones existan. Los ámbitos y cada permiso concreto deben confirmarse antes de implementar.

La propuesta distingue configuración organizativa y de usuarios, y administración de auditoría para Superadmin, de supervisión global de agregados e indicadores para Coordinador. No convierte ninguna de estas responsabilidades en un bypass general de autorización ni agrega entidades al alcance EVA 2.

## Conflictos que deben resolverse

La administración de Item por Superadmin/Coordinador es la propuesta actual y **reemplaza la suposición conflictiva de que Delegado administra ítems**. No tratar esta sustitución como decisión ya aprobada por el profesor.

El rol obligatorio y único, la delegación obligatoria en los roles operativos y el alcance global condicionado al rol ya están aprobados. Quedan por confirmar las operaciones concretas, los límites de consulta y los efectos de cambiar rol, delegación o cargo, incluida auditoría. La revocación por desactivación ya pertenece al acceso básico; no se extiende a cambios de asignación sin una política aprobada.

### Política técnica implementada para usuarios

`es_superadmin` y `exigir_superadmin` exigen autenticación, vigencia y rol Superadmin. `is_staff`, `is_superuser`, cargo, delegación y tokens de rol en sesión no conceden autoridad. La primera cuenta se prepara fuera del CRUD mediante el procedimiento del README.

Los guardas HTTP preceden a la consulta del objetivo y a la selección del método permitido. Anónimos y sesiones revocadas se redirigen al acceso; otros roles reciben 403. Cada servicio mutante revalida el actor persistido, sin confiar en una instancia antigua o con rol falsificado.

La propia cuenta de Superadmin no puede desactivarse ni eliminarse. El último Superadmin activo no puede eliminarse, desactivarse ni cambiar de rol. Un Superadmin inactivo no cuenta como reemplazo. El cambio de rol propio con reemplazo conduce al inicio, no al listado exclusivo. La edición no modifica privilegios técnicos.

Guardas y mutaciones comparten transacción. En SQLite, una actualización neutra adquiere el bloqueo de escritor antes de leer las condiciones; `select_for_update` no aporta bloqueos de fila allí. En motores que soportan bloqueos de fila se adquieren en orden común, pero no se declara verificación de esos motores. Un conflicto se rechaza sin reintento y no deja cambios parciales.

## Verificación futura

Para cada permiso aprobado, probar acceso autorizado, anónimo y de otro rol o delegación en servidor. La interfaz puede reflejar permisos, pero la autorización debe verificarse en la operación. El inicio protegido no demuestra autorización de negocio.

El acceso básico autentica por correo, deniega cuentas inactivas y revoca sus sesiones incluso tras reactivarlas. La navegación utiliza `request.user.rol`; un rol falsificado en sesión no cambia el menú ni la identidad. Las banderas técnicas tampoco seleccionan otra pantalla. Solo usuarios tiene permisos operativos; no se implementan ámbitos de los demás módulos.

La salida y las escrituras de usuarios exigen POST y CSRF. Los inicios distinguen usuarios disponible para Superadmin de las demás acciones no implementadas. Expiración, límites de intentos y recordar sesión siguen sin adoptar; no es un acceso listo para producción. La revisión nativa permanece pendiente. Los casos y sus límites están en el [plan de pruebas](plan-pruebas.md).
