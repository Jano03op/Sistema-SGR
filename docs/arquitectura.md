# Arquitectura, datos y roles

## Alcance y estado

SGR es un monolito modular de Django: sus aplicaciones comparten un despliegue y una base de datos. No está listo ni validado para producción.

Django organiza el código con **MVT**: los modelos representan datos, las vistas procesan solicitudes y permisos, y las plantillas generan HTML. `urls.py` dirige cada solicitud a su vista:

```text
Navegador → URL → Vista → Modelo / servicios → Plantilla → HTML
```

`config/` reúne la configuración del proyecto; `cuentas/`, `organizacion/`, `indicadores/`, `agenda/` y `actividades/` separan responsabilidades. Registrar una aplicación no conecta automáticamente sus rutas.

EVA 2 propone seis entidades, **pendientes de validación del profesor**: Delegacion y Cargo (Organización), Usuario (Cuentas), Item, Periodo y Meta (Indicadores). Actividades, compromisos, evidencias, transacciones, flujos de estados y tableros calculados se difieren a la evaluación siguiente. Sus carpetas y menús no acreditan implementación.

Cuentas implementa identidad, acceso por correo, revocación, CRUD exclusivo de Administrador activo y Mi cuenta para los cuatro roles. La recuperación sin sesión y SMTP se describen en [su guía](recuperacion-contrasena.md). Organización tiene catálogos mínimos, no CRUD. Indicadores, Agenda y Actividades no tienen rutas de negocio conectadas.

Las rutas conectadas son `/`, `/login/`, `/cuentas/inicio/`, `/cuentas/salir/` (POST), `/cuentas/mi-cuenta/`, `/cuentas/mi-cuenta/contrasena/` (POST), `/cuentas/usuarios/`, `/cuentas/usuarios/nuevo/`, `/cuentas/usuarios/<pk>/editar/` y `/cuentas/usuarios/<pk>/eliminar/`. Recuperación publica solicitud, enviado, confirmación con uid/token y completado. `/admin/` es administración técnica de Django, no CRUD alternativo de negocio. Los demás tableros son maquetas sin datos ni acciones operativas.

## Datos y restricciones

| Entidad | Contrato | Estado |
|---|---|---|
| Delegacion | Identificador y nombre obligatorio, máximo 150; nombres repetidos permitidos | Implementada |
| Cargo | Identificador y nombre obligatorio, máximo 150; nombres repetidos permitidos; puesto laboral, no permiso | Implementada |
| Usuario | Correo, contraseña, nombres, apellidos, rol, delegación, cargo, estado activo y versión de sesión | Implementada |
| Item | Identificador, nombre requerido y pertenencia a un Cargo | Propuesta |
| Periodo | Identificador, nombre, inicio y fin; inicio no posterior a fin; solapamientos por acordar | Propuesta |
| Meta | Identificador, Item, Periodo, objetivo > 0 y peso entre 0 y 100; par Item/Periodo único | Propuesta |

Meta configura un ítem por periodo, no es catálogo independiente ni lleva otra FK Cargo: se obtiene desde Item. Muchos ítems pueden corresponder a un cargo. La suma de pesos por cargo y periodo debe ser 100 **solo al completar la configuración**; un borrador parcial no es una configuración completa inválida. La operación y validación agregada están por diseñar.

`cuentas.Usuario` es `AbstractUser` sin `username`; `email` es el identificador obligatorio, único, máximo 254, normalizado con `strip().lower()`. Django valida su sintaxis; no se agrega SMTPUTF8. Nombres y apellidos son obligatorios, hasta 150 cada uno, con recorte exterior y rechazo de blancos. La contraseña se valida con Django y se almacena como hash, conservando sus espacios.

Cada usuario tiene un rol explícito (`TextChoices`, máximo 13, sin predeterminado) y como máximo una delegación y un cargo. Ambas FK usan `PROTECT` y `related_name="usuarios"`: muchos usuarios pueden compartir catálogo. SQL exige rol permitido y FK condicionales; `save` llama a `full_clean`, normaliza y valida el estado efectivo de los guardados parciales. Correo tiene unicidad exacta y `Lower(email)` para diferencias ASCII en SQLite; no se promete unicidad Unicode universal para SQL directo. Escrituras masivas omiten validadores Python: no garantizan formato, recorte ni contraseñas.

Las tablas principales son `cuentas_usuario`, `organizacion_delegacion` y `organizacion_cargo`, además de tablas técnicas y relaciones M2M de Django. No se añade auditoría de negocio. Los detalles técnicos y restricciones históricos completos se conservan en el [diccionario archivado](archivo/eva2/docs/diccionario-datos.md), que no define la configuración actual.

## Roles: acuerdo no equivale a permiso implementado

| Rol fijo | Asignación | Responsabilidad acordada y disponibilidad |
|---|---|---|
| Administrador | Delegación/cargo opcionales, 0..1 cada uno | CRUD de cuentas implementado con protecciones; no autoridad irrestricta |
| Coordinador | Delegación/cargo opcionales, 0..1 cada uno | Crear delegaciones y asignar un usuario existente como delegado; pendiente, no crea cuentas |
| Delegado | Una delegación obligatoria; cargo opcional | Asignar metas e ítems, verificar y reasignar actividades y compromisos; pendiente |
| Funcionario | Una delegación y un cargo obligatorios | Ejecutar lo asignado, registrar avances y evidencias; pendiente |

Administrador y Coordinador tienen alcance global **solo para operaciones permitidas**; Delegado actúa en su delegación y Funcionario sobre lo asignado dentro de ella. Delegación vacía nunca concede autoridad. No hay jerarquía automática, roles editables o temporales; Cargo no concede permisos. “Asignar” no autoriza crear, editar o eliminar metas e ítems. `is_staff`, `is_superuser` y `create_superuser` son mecanismos técnicos, no roles de producto. Ocultar un menú no protege una ruta.

Quedan por acordar permisos de catálogos/cargos, gestión de metas e ítems, periodos, auditoría, agregados e indicadores; si el delegado elegido debe tener previamente ese rol y si debe ser único por delegación; y los efectos e historial de cambios de rol, delegación o cargo. No inferir permisos de esas lagunas.

## Fronteras de seguridad vigentes

- El servidor autoriza antes de buscar objetivos: anónimos y sesiones revocadas van al acceso; otros roles reciben 403 en usuarios. Servicios revalidan al actor persistido. GET no muta; escrituras y salida requieren POST y CSRF. Login rota sesión y aplica redirección segura de Django para `next`; credenciales inválidas e inactivas comparten error genérico.
- No se puede desactivar ni borrar la cuenta administrativa propia ni reducir el último Administrador activo; cambiar el rol propio exige reemplazo activo. La edición conserva privilegios técnicos. Se protegen referencias e historial administrativo de autor y objetivo (`LogEntry`); membresías técnicas no son historial. No se crea auditoría nueva.
- `version_sesion` es no editable, inicial 0. Cada transición persistida de actividad la incrementa e invalida cookies en su próxima resolución; reactivar no revive sesiones. Contraseña y versión participan en el hash incluso con claves de respaldo. No se cancelan peticiones en curso. `update`/`bulk_update` públicos rechazan actividad y versión; SQL directo no es frontera de autorización.
- Mi cuenta consulta identidad propia, sin identificador de objetivo ni edición de perfil. Cambiar contraseña exige la actual, confirmación y validadores; rechaza campos adicionales. Relee identidad y hash bajo protección de escritura; conserva y rota la sesión actual, revoca las demás sin cambiar la versión.
- Servicios y CAS de estado/versión trabajan en transacción. SQLite toma bloqueo de escritor, no de fila. Conflictos y bloqueos rechazan sin reintento ni cambios parciales (409 en CRUD). No hay versión de formulario GET/POST ni garantía multiproceso o para otros motores. Tras rollback externo, recargar instancias.

Expiración de sesión, límites de intentos y recordar sesión siguen sin adoptar. El plazo del token de recuperación no es una política de expiración de sesiones. Las pruebas históricas distinguen reglas puras, ORM/SQLite y HTTP; no prueban navegador, MySQL ni producción. Consultar [pruebas](plan-pruebas.md) y [desarrollo](desarrollo.md) para continuar sin ampliar estas garantías.
