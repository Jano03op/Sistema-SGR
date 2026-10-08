# Diccionario de datos: identidad y propuestas EVA 2

Usuario, Delegacion y Cargo tienen modelos y migraciones iniciales nuevas. Esta unidad no aplica migraciones sobre datos locales: las tablas se verifican en SQLite de pruebas en memoria. Item, Periodo y Meta siguen siendo propuestas, no modelos implementados.

## Entidades y reglas

| Entidad | Datos | Estado y regla |
|---|---|---|
| Delegacion | Identificador, nombre | Implementado: nombre obligatorio de hasta 150 caracteres, sin unicidad de nombre |
| Cargo | Identificador, nombre | Implementado: nombre obligatorio de hasta 150 caracteres; no concede permisos |
| Usuario | Correo, contraseña, nombres, apellidos, rol, delegación, cargo, estado activo | Implementado: contrato aprobado y garantías detalladas abajo |
| Item | Identificador, nombre, cargo | Propuesto: pertenece a un Cargo; nombre requerido |
| Periodo | Identificador, nombre, inicio, fin | Propuesto: inicio no posterior a fin; solapamientos por acordar |
| Meta | Identificador, ítem, periodo, objetivo, peso | Propuesto: par ítem/periodo único; objetivo > 0; peso entre 0 y 100 |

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
| Correo (`email`) | Obligatorio, único e identificador de acceso; máximo 254 caracteres | Dirección completa con `strip().lower()` antes de validar; límites de escrituras directas abajo |
| Contraseña (`password`) | Los gestores validan con Django y almacenan el hash mediante `set_password` | No asignar contraseñas en texto plano al campo; login propio pendiente |
| Nombres y apellidos (`first_name`, `last_name`) | Obligatorios, hasta 150 caracteres cada uno; espacios externos eliminados | Se rechazan valores vacíos o compuestos solo por espacios |
| Rol (`rol`) | Exactamente uno, obligatorio: Superadmin, Coordinador, Delegado o Funcionario | `TextChoices`, sin valor predeterminado; restricción SQL del conjunto permitido |
| Delegación | Exactamente una para Delegado y Funcionario; opcional para Superadmin y Coordinador | Cambios de asignación y conservación de historial por acordar |
| Cargo | Exactamente uno para Funcionario; opcional para los demás roles | Cambios de cargo y conservación de historial por acordar |
| Estado activo (`is_active`) | Admite `True` o `False` explícitos en los gestores | Persistencia probada; denegación HTTP y revocación de sesiones pendientes |

El rol es una clasificación fija del producto, no un catálogo editable ni una asignación temporal. Cargo representa el puesto laboral y no concede permisos por sí mismo.

### Obligatoriedad y alcance por rol

| Rol | Delegación | Cargo | Alcance de negocio |
|---|---|---|---|
| Superadmin | Opcional, 0..1 | Opcional, 0..1 | Global únicamente para operaciones permitidas a su rol |
| Coordinador | Opcional, 0..1 | Opcional, 0..1 | Global únicamente para operaciones permitidas a su rol |
| Delegado | Obligatoria, exactamente 1 | Opcional, 0..1 | Su delegación, según permisos de la operación |
| Funcionario | Obligatoria, exactamente 1 | Obligatorio, exactamente 1 | Su delegación, según permisos de la operación |

La ausencia de delegación nunca concede autoridad. Una delegación informada en un rol global tampoco reemplaza su política de permisos. El alcance global no significa acceso automático a toda operación; véase [roles y permisos](roles-permisos.md).

## Identidad: implementación técnica

`Usuario(AbstractUser)` elimina `username`. `AUTH_USER_MODEL` apunta a `cuentas.Usuario`; `USERNAME_FIELD` es `email`. Las futuras referencias a identidad deben utilizar `settings.AUTH_USER_MODEL` en declaraciones de relaciones y `get_user_model()` en ejecución.

Los identificadores `email`, `password`, `first_name`, `last_name`, `is_active`, `create_user` y `create_superuser` se conservan por integración con Django. Las clases, ayudas y mensajes propios usan español profesional.

`GestorUsuario` es serializable con `use_in_migrations=True`. `create_user` rechaza `is_staff=True` e `is_superuser=True`; los gestores rechazan cadenas, enteros y valores nulos en banderas booleanas. `create_superuser` requiere un rol explícito válido y ambas banderas técnicas verdaderas. Estas banderas no se traducen a un rol ni prueban permisos de producto.

`REQUIRED_FIELDS` incluye nombres, apellidos y rol. Delegación y cargo no son universalmente obligatorios; cuando el rol elegido los exige, deben proporcionarse en el alta técnica. El asistente estándar no añade preguntas condicionales para estas FK.

### Validación y restricciones

- Los validadores puros se comparten entre normalización, `clean` y altas mediante el gestor. El ORM verifica además existencia de las FK, longitudes, unicidad y restricciones.
- `full_clean` normaliza antes de validar los campos. `save` lo invoca explícitamente: Django no lo hace por defecto. Para `update_fields`, se valida el estado persistido combinado con los campos incluidos; cambios excluidos no justifican quitar una FK requerida ni cambiar de rol.
- SQL exige rol válido, delegación no nula para Delegado/Funcionario y cargo no nulo para Funcionario. Los demás roles admiten relaciones opcionales; un valor nulo nunca es una autorización.
- `email.unique` protege duplicados exactos y `UniqueConstraint(Lower('email'))` protege diferencias de mayúsculas ASCII en el SQLite probado. No se utiliza SQL ni colación MySQL copiada.
- `bulk_create`, `QuerySet.update` y SQL directo omiten `save` y los validadores Python. Solo se garantizan allí las restricciones efectivamente definidas en la base; no se promete recorte de espacios, formato de correo ni validación de contraseñas.
- Python `lower` normaliza Unicode en las direcciones admitidas por Django. SQLite `lower` no ofrece la misma cobertura: las escrituras directas no tienen una garantía universal de unicidad Unicode. Django acepta dominios Unicode, pero rechaza partes locales como `ána`; no se añade soporte SMTPUTF8.

### Migraciones y datos locales

`organizacion.0001_initial` crea Cargo y Delegacion sin dependencias. `cuentas.0001_initial` crea Usuario y depende de esa migración y de `auth.0012_alter_user_first_name_max_length`. El gestor y las cuatro restricciones de Usuario quedan registrados en la migración inicial.

La base nueva predeterminada es `db_identidad.sqlite3`; se acepta `DJANGO_DB_NAME=:memory:`. La configuración rechaza la ruta del `db.sqlite3` anterior. Las migraciones se generan de nuevo y las pruebas las aplican únicamente en memoria; no se inspeccionan, reinician ni migran datos anteriores.

### Decisiones pendientes fuera de esta unidad

| Tema | Pendiente |
|---|---|
| Autenticación | Login por correo, denegación HTTP de cuentas inactivas y revocación de sesiones |
| Cambios de asignación | Historial, auditoría y efectos sobre sesiones y permisos |
| Primer administrador | Procedimiento operativo de alta; no se asigna rol implícito en el gestor |
| Datos existentes | Cualquier transición futura exige diseño y autorización separados |
| Operaciones | CRUD y controles de ámbito/permiso en servidor |

El alcance EVA 2 conserva las seis entidades; solo las tres de identidad se implementan aquí. Esta documentación no autoriza operaciones sobre datos locales.

## Bajas y protección

Las FK de Usuario a Cargo y Delegacion usan `PROTECT`: su borrado mediante ORM falla si están referenciados. Los catálogos sin referencias pueden borrarse. La respuesta de formularios y HTTP ante esa protección queda pendiente.

Un usuario sin referencias protegidas puede borrarse físicamente; desactivarlo no equivale a eliminarlo. No se crean tablas ficticias de historial. Las referencias técnicas heredadas de Django no constituyen historial del producto, y esta unidad no promete proteger todas las referencias que se agreguen en el futuro.
