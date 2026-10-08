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
- Esta entrega no prepara catálogos de demostración ni implementa operaciones de otras aplicaciones, auditoría o garantías de producción. La preparación opcional del equipo corresponde a E2, todavía fuera de este alcance.
