# Integrar otras aplicaciones con Cuentas

Cuentas conserva la identidad y centraliza las mutaciones autorizadas de usuarios. Las otras aplicaciones deben referenciar sus modelos y utilizar sus servicios, sin depender de los formularios para acceder al contrato de datos.

## Contrato compartido

`cuentas/contratos.py` define `CAMPOS_USUARIO`, `CAMPOS_ESTADO` y `estado_usuario(usuario)`, sin importar formularios, vistas ni modelos. Formularios y servicios utilizan los mismos objetos; los nombres siguen disponibles en `cuentas.formularios` por compatibilidad.

- `CAMPOS_USUARIO`: `email`, `first_name`, `last_name`, `rol`, `delegacion`, `cargo`, `is_active`, en ese orden.
- `CAMPOS_ESTADO`: los campos anteriores más `password`, `version_sesion`, `is_staff`, `is_superuser`. Es una instantánea para detectar cambios, no una lista de campos editables ni datos para exponer al cliente.
- `estado_usuario(usuario)`: devuelve una tupla con los valores anteriores; las relaciones se capturan como `delegacion_id` y `cargo_id`, sin cargar los catálogos. Capturar antes de modificar la instancia y conservar para la edición.

## Servicios de escritura existentes

Importar desde `cuentas.servicios`:

| Entrada | Uso |
| --- | --- |
| `crear_usuario(actor, datos)` | Crear una cuenta; devuelve el usuario. Requiere contraseña. |
| `editar_usuario(actor, usuario_id, datos, estado_original)` | Editar con la instantánea original; devuelve el usuario. Un estado desactualizado produce `ConflictoUsuario`; recargar antes de reintentar. |
| `eliminar_usuario(actor, usuario_id)` | Eliminar si las protecciones administrativas e históricas lo permiten; no devuelve un usuario. Las referencias protegidas pueden impedir la eliminación. |

`datos` debe incluir todos los campos de `CAMPOS_USUARIO`, con instancias de catálogo o `None` en las relaciones y un booleano en `is_active`. Solo admite además `contrasena1` y `contrasena2`, que deben coincidir. En edición, omitir ambos o enviarlos vacíos conserva la contraseña. No enviar campos técnicos, claves de identidad ni una instantánea como datos editables.

Los servicios vuelven a leer y autorizar al actor persistido: debe ser un Administrador activo y autenticado. No conceder permisos de producto por `is_staff` o `is_superuser`, ni asumir que un rol habilita operaciones de otra aplicación. Cada operación necesita su propia política. No mutar cuentas mediante `save()`, `update()`, gestores o formularios para eludir los servicios; se deben conservar las protecciones del último administrador, la revocación de sesiones y la integridad de referencias históricas.

## Relaciones y propiedad

- Cuentas es propietaria de `cuentas.Usuario` y de sus migraciones. Para nuevas relaciones a usuarios, utilizar `models.ForeignKey(settings.AUTH_USER_MODEL, ...)`, no importar directamente `Usuario` en el modelo de otra aplicación. La aplicación que declara la nueva relación mantiene su propia migración.
- Organización es propietaria de `organizacion.Delegacion`, `organizacion.Cargo` y sus migraciones. Referenciar los catálogos mediante cadenas como `"organizacion.Delegacion"` o `"organizacion.Cargo"` y definir explícitamente la política de eliminación de cada nueva relación.
- Para consultar identidad en ejecución, usar `django.contrib.auth.get_user_model()`. Para modificar cuentas, usar los servicios anteriores, no contratos importados desde formularios, SQL directo ni escrituras que eludan la autorización. La consulta de un modelo no concede permiso para una operación.

### Modelos actuales y asignaciones

| Modelo | Datos y relaciones actuales |
| --- | --- |
| `cuentas.Usuario` | `AbstractUser` sin `username`; correo único de hasta 254 caracteres, nombres/apellidos de hasta 150, un rol de hasta 13, contraseña almacenada como hash y estado activo. Conserva fechas, banderas y relaciones técnicas de Django; `version_sesion` no es editable. |
| `organizacion.Delegacion` | `id` (`BigAutoField`) y `nombre` obligatorio de hasta 150 caracteres, sin unicidad de nombre. |
| `organizacion.Cargo` | `id` (`BigAutoField`) y `nombre` obligatorio de hasta 150 caracteres, sin unicidad de nombre ni autoridad derivada del cargo. |

Usuario tiene dos FK `PROTECT`, anulables en el esquema y con `related_name="usuarios"`, a esos catálogos. La obligatoriedad es condicional y se valida también en servidor y mediante restricciones de base:

| Rol | Delegación | Cargo |
| --- | --- | --- |
| Administrador / Coordinador | Opcional | Opcional |
| Delegado | Obligatoria | Opcional |
| Funcionario | Obligatoria | Obligatorio |

La delegación no concede permisos por sí sola; el alcance de cada operación debe respetar su política. No se implementan aquí operaciones adicionales de esos roles. Las referencias protegidas y el historial administrativo pueden impedir bajas; no se declara auditoría nueva.

### Dependencias de migraciones

`organizacion.0001_initial` crea ambos catálogos sin dependencias. `cuentas.0001_initial` depende de ella y de `auth.0012_alter_user_first_name_max_length`. Después, `cuentas.0002_usuario_version_sesion` y `cuentas.0003_renombrar_superadmin_administrador` forman la cadena vigente. No editar esas migraciones para integrar otra aplicación.

Cada aplicación mantiene sus modelos y migraciones. En una nueva migración que referencia usuarios, utilizar la dependencia intercambiable `migrations.swappable_dependency(settings.AUTH_USER_MODEL)` que genera Django; para catálogos, revisar la dependencia generada hacia Organización. Coordinar cambios entre propietarios, no copiar tablas ni reescribir migraciones compartidas. Esta entrega no cambia el esquema.

## Prerrequisitos y demostración local

Seguir el [procedimiento PowerShell del README](../README.md#demostración-del-equipo-base-nueva-y-preparación-explícita) para una base nueva aislada, clave privada estable, migraciones y primera cuenta Administrador. No apuntar a bases existentes del equipo o de producción. El procedimiento está documentado, no ejecutado sobre datos locales por esta entrega.

Los formularios de alta y edición consultan sus querysets actuales e informan si faltan delegaciones o cargos. Los avisos no son campos POST, no ocultan roles ni reemplazan la validación. Administrador y Coordinador siguen utilizables con ambos catálogos vacíos; Delegado y Funcionario no pueden omitir sus asignaciones obligatorias.

Una persona autorizada puede ejecutar **solo en la base de desarrollo elegida**:

```powershell
python manage.py preparar_catalogos_demo --confirmar-demo
```

El comando requiere DEBUG activo y confirmación explícita antes de acceder a los catálogos. Crea o reutiliza una única coincidencia exacta de `Delegación de demostración` y `Cargo de demostración`, sin cuentas, contraseñas ni sobrescrituras de registros existentes. Otros catálogos se conservan. Si una muestra tiene más de una coincidencia, aborta y solicita revisión del responsable; no elige `first()` ni elimina duplicados. Revisa ambas muestras antes de escribir y revierte toda la ejecución si falla una creación. Si faltan tablas, informa que se revisen la base aislada y las migraciones; no las ejecuta automáticamente.

La repetición es secuencial: **no invocar concurrentemente**. Los nombres no tienen una restricción única, por lo que no se promete idempotencia concurrente. DEBUG es una condición de desarrollo, no una frontera global de seguridad. No es una semilla de producción, una puerta de acceso ni un reemplazo del futuro CRUD de Organización. No se implementan otros módulos ni se acredita preparación para producción; la revisión nativa sigue pendiente.
