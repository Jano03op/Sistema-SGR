# Permisos propuestos, todavía sin aplicación

El contrato de rol y alcance de Usuario está **aprobado como decisión de negocio**. La matriz de operaciones sigue siendo una **propuesta pendiente de acuerdo y validación**. No existen controles de permisos de negocio implementados; ocultar un menú no autoriza ni protege una ruta.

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
| Identidades de usuarios | Administrar según contrato | Consultar según ámbito | Pendiente | Propia, pendiente |
| Ítems | Administrar | Administrar | Consultar ámbito acordado | Consultar ámbito acordado |
| Periodos y metas | Administrar | Configurar | Consultar ámbito acordado | Consultar ámbito acordado |
| Administración de auditoría | Administrar según política pendiente | Pendiente | Pendiente | Pendiente |
| Agregados e indicadores | Pendiente, sin acceso implícito | Supervisar con alcance global dentro de sus permisos | Pendiente | Pendiente |

“Administrar” propone crear, consultar, editar y dar de baja según reglas; no demuestra que esas operaciones existan. Los ámbitos y cada permiso concreto deben confirmarse antes de implementar.

La propuesta distingue configuración organizativa y de usuarios, y administración de auditoría para Superadmin, de supervisión global de agregados e indicadores para Coordinador. No convierte ninguna de estas responsabilidades en un bypass general de autorización ni agrega entidades al alcance EVA 2.

## Conflictos que deben resolverse

La administración de Item por Superadmin/Coordinador es la propuesta actual y **reemplaza la suposición conflictiva de que Delegado administra ítems**. No tratar esta sustitución como decisión ya aprobada por el profesor.

El rol obligatorio y único, la delegación obligatoria en los roles operativos y el alcance global condicionado al rol ya están aprobados. Quedan por confirmar las operaciones concretas, los límites de consulta y los efectos de cambiar rol, delegación o cargo, incluida auditoría. La revocación por desactivación ya pertenece al acceso básico; no se extiende a cambios de asignación sin una política aprobada.

### Política técnica propuesta, no aprobada ni implementada

Se propone que las marcas técnicas `is_staff` e `is_superuser` no otorguen permisos del producto por sí solas. Su relación con el rol Superadmin y con el alta del primer administrador debe confirmarse antes de implementar; el nombre del rol no implica el bypass técnico de Django.

## Verificación futura

Para cada permiso aprobado, probar acceso autorizado, anónimo y de otro rol o delegación en servidor. La interfaz puede reflejar permisos, pero la autorización debe verificarse en la operación. El inicio protegido no demuestra autorización de negocio.

El acceso básico autentica por correo, deniega cuentas inactivas y revoca sus sesiones incluso tras reactivarlas. La navegación utiliza `request.user.rol` con los cuatro valores capitalizados persistidos; un rol falsificado en sesión no cambia el menú ni la identidad. Las banderas técnicas tampoco seleccionan otra pantalla. Esto no concede permisos operativos ni implementa ámbitos de consulta.

La salida exige POST y CSRF. Los cuatro inicios indican que los datos y las acciones de negocio no están implementados. Expiración, límites de intentos y recordar sesión siguen sin adoptar; no es un acceso listo para producción. La revisión nativa permanece pendiente. Los casos y sus límites están en el [plan de pruebas](plan-pruebas.md).
