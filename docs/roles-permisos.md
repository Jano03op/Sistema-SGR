# Permisos propuestos, todavía sin aplicación

Toda esta matriz es una **propuesta pendiente de acuerdo y validación**. No existen controles de permisos de negocio implementados; ocultar un menú no autoriza ni protege una ruta.

## Rol no es Cargo

Superadmin, Coordinador, Delegado y Funcionario son roles fijos propuestos. Cargo es un maestro de puestos laborales utilizado para organizar ítems. No crear un CRUD de roles a partir del catálogo Cargo.

## Matriz para discutir

| Recurso u operación | Superadmin | Coordinador | Delegado | Funcionario |
|---|---|---|---|---|
| Delegaciones y cargos | Administrar | Consultar | Consultar ámbito acordado | Consultar ámbito acordado |
| Identidades de usuarios | Administrar según contrato | Consultar según ámbito | Pendiente | Propia, pendiente |
| Ítems | Administrar | Administrar | Consultar ámbito acordado | Consultar ámbito acordado |
| Periodos y metas | Administrar | Configurar | Consultar ámbito acordado | Consultar ámbito acordado |

“Administrar” propone crear, consultar, editar y dar de baja según reglas; no demuestra que esas operaciones existan. Los ámbitos y cada permiso concreto deben confirmarse antes de implementar.

## Conflictos que deben resolverse

La administración de Item por Superadmin/Coordinador es la propuesta actual y **reemplaza la suposición conflictiva de que Delegado administra ítems**. No tratar esta sustitución como decisión ya aprobada por el profesor.

Definir usuarios sin delegación, rol nullable, acceso global y límites territoriales. No asignar permisos implícitos por un campo vacío. Las decisiones deben quedar en la tarea del módulo y actualizar esta matriz.

## Verificación futura

Para cada permiso aprobado, probar acceso autorizado, anónimo y de otro rol o delegación en servidor. La interfaz puede reflejar permisos, pero la autorización debe verificarse en la operación. La maqueta de login no constituye autenticación y no debe aceptar credenciales.
