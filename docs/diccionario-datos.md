# Diccionario de datos propuesto

Este contrato guía el diseño pendiente; no describe tablas nuevas existentes. Las decisiones de negocio aprobadas para Usuario se distinguen de las propuestas técnicas y de los asuntos todavía abiertos.

## Entidades y reglas

| Entidad | Datos propuestos | Regla pendiente de implementación |
|---|---|---|
| Delegacion | Identificador, nombre | Nombre requerido; política de unicidad por acordar |
| Cargo | Identificador, nombre | Puesto laboral; no reemplaza al rol de autorización |
| Usuario | Correo, contraseña, nombres, apellidos, rol, delegación, cargo, estado activo | Contrato de negocio aprobado abajo; modelo y persistencia pendientes |
| Item | Identificador, nombre, cargo | Un ítem pertenece a un Cargo; nombre requerido |
| Periodo | Identificador, nombre, inicio, fin | Inicio no posterior a fin; solapamientos por acordar |
| Meta | Identificador, ítem, periodo, objetivo, peso | Par ítem/periodo único; objetivo > 0; peso entre 0 y 100 |

## Relaciones

- `Item -> Cargo`: muchos ítems pueden corresponder a un cargo.
- `Usuario -> Delegacion`: cada usuario tiene 0..1 delegación; una delegación puede tener muchos usuarios. Es obligatoria para Delegado y Funcionario.
- `Usuario -> Cargo`: cada usuario tiene 0..1 cargo; un cargo puede tener muchos usuarios. Es obligatorio para Funcionario.
- `Meta -> Item` y `Meta -> Periodo`: configuración única por par.
- Meta **no lleva otra FK Cargo**: el cargo se obtiene mediante su Item.
- La suma de pesos debe ser 100 por cargo y periodo **solo al completar la configuración**. Un borrador parcial no debe confundirse con una configuración completa inválida.
- La operación de completar configuración y su validación agregada deben diseñarse con el equipo; no están implementadas.

## Usuario: contrato de negocio aprobado

| Dato | Decisión aprobada | Límite o asunto pendiente |
|---|---|---|
| Correo | Obligatorio, único e identificador de acceso | Normalización y comparación de mayúsculas/minúsculas por acordar |
| Contraseña | Almacenada mediante hash de Django, nunca como texto plano | Integración con la identidad definitiva pendiente |
| Nombres y apellidos | Datos de identificación | Longitudes y obligatoriedad por acordar |
| Rol | Exactamente uno, obligatorio: Superadmin, Coordinador, Delegado o Funcionario | Representación técnica pendiente; no asumir un rol privilegiado por defecto |
| Delegación | Exactamente una para Delegado y Funcionario; opcional para Superadmin y Coordinador | Cambios de asignación y conservación de historial por acordar |
| Cargo | Exactamente uno para Funcionario; opcional para los demás roles | Cambios de cargo y conservación de historial por acordar |
| Estado activo | Un usuario inactivo no puede autenticarse | Revocación de sesiones ya abiertas por acordar |

El rol es una clasificación fija del producto, no un catálogo editable ni una asignación temporal. Cargo representa el puesto laboral y no concede permisos por sí mismo.

### Obligatoriedad y alcance por rol

| Rol | Delegación | Cargo | Alcance de negocio |
|---|---|---|---|
| Superadmin | Opcional, 0..1 | Opcional, 0..1 | Global únicamente para operaciones permitidas a su rol |
| Coordinador | Opcional, 0..1 | Opcional, 0..1 | Global únicamente para operaciones permitidas a su rol |
| Delegado | Obligatoria, exactamente 1 | Opcional, 0..1 | Su delegación, según permisos de la operación |
| Funcionario | Obligatoria, exactamente 1 | Obligatorio, exactamente 1 | Su delegación, según permisos de la operación |

La ausencia de delegación nunca concede autoridad. Una delegación informada en un rol global tampoco reemplaza su política de permisos. El alcance global no significa acceso automático a toda operación; véase [roles y permisos](roles-permisos.md).

## Identidad: propuesta técnica antes de migrar

La base usa el usuario predeterminado de Django y no define `Usuario` personalizado ni modelos de negocio personalizados. El contrato anterior está aprobado como negocio, no implementado en el esqueleto; el login continúa deshabilitado.

Se recomienda `Usuario(AbstractUser)` como identidad personalizada, a confirmar y adaptar al acceso por correo antes de las primeras migraciones de las aplicaciones. Se propone una enumeración de los cuatro roles fijos, sin valor privilegiado implícito. Estas recomendaciones no describen código existente.

La elección deberá documentar `AUTH_USER_MODEL` y la convención futura de referencias mediante `settings.AUTH_USER_MODEL`. No se copiarán a ciegas modelos o migraciones de `accounts.User` del proyecto hermano, ni supuestos de colación o limitación de intentos de MySQL.

### Decisiones técnicas abiertas

| Tema | Pendiente de resolver antes de implementar |
|---|---|
| Correo | Normalización y política de duplicados que solo difieren en mayúsculas/minúsculas |
| Identificación | Longitudes y obligatoriedad de nombres y apellidos |
| Cambios de asignación | Tratamiento de cambios de rol, delegación y cargo; referencias históricas, auditoría y revocación de sesiones |
| Primer administrador | Procedimiento de alta inicial y correspondencia entre identidad técnica y rol de producto |
| Bajas | Eliminación protegida frente a desactivación, conservación de referencias y cumplimiento de la rúbrica |
| Datos existentes | Tratamiento de los datos actuales en SQLite y transición de identidad, sin asumir un reinicio de la base |

El alcance EVA 2 conserva las seis entidades: Delegacion, Cargo, Usuario, Item, Periodo y Meta. Esta documentación no autoriza modelos, migraciones ni cambios de datos.

## Bajas y protección

Se propone permitir borrar catálogos sin referencias y usar `PROTECT` cuando existan referencias. La respuesta de formularios y HTTP ante esa protección debe probarse por separado.

Desactivar un usuario no equivale a eliminarlo. La baja admitida por la rúbrica, retención de referencias y eventual eliminación de identidad requieren validación; no se afirma una aprobación existente.
