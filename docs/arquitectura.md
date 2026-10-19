# Arquitectura, datos y roles

## Alcance y estado

SGR es un monolito modular de Django: sus aplicaciones comparten un despliegue y una base de datos. No está listo ni validado para producción.

Django organiza el código con **MVT**: los modelos representan datos, las vistas procesan solicitudes y permisos, y las plantillas generan HTML. `urls.py` dirige cada solicitud a su vista:

```text
Navegador → URL → Vista → Modelo / servicios → Plantilla → HTML
```

`config/` reúne la configuración del proyecto; `cuentas/`, `organizacion/`, `indicadores/`, `agenda/`, `actividades/` y `portal/` separan responsabilidades. Registrar una aplicación no conecta automáticamente sus rutas.

EVA 2 propone seis entidades, **pendientes de validación del profesor**: Delegacion y Cargo (Organización), Usuario (Cuentas), Item, Periodo y Meta (Indicadores). La entrega posterior de Actividades incorpora actividad, evidencia y decisiones históricas. Compromisos y agenda de escritura siguen diferidos. Portal implementa tableros calculados y consulta del Tubo, sin modelos propios ni segunda fuente de actividades; sus límites y estructura están en [Portal integrado](portal-integrado.md).

Cuentas implementa identidad, acceso por correo, revocación, CRUD exclusivo de Administrador activo y Mi cuenta para los cuatro roles. La recuperación sin sesión y SMTP se describen en [su guía](recuperacion-contrasena.md). Organización tiene CRUD de Delegacion/Cargo y activación/desactivación bajo `/organizacion/`, exclusivo de Administradores activos. Indicadores incorpora configuración de pautas/metas por Delegado y períodos por Administrador bajo `/indicadores/`; Actividades tiene operaciones conectadas bajo `/actividades/`, incluida asignación por Delegado y entrega por el receptor. Agenda sigue sin operaciones propias; `/portal/tubo/` consulta la marca canónica existente.

Las rutas conectadas son `/`, `/login/`, `/cuentas/inicio/`, `/cuentas/salir/` (POST), `/cuentas/mi-cuenta/`, `/cuentas/mi-cuenta/contrasena/` (POST), `/cuentas/usuarios/`, `/cuentas/usuarios/nuevo/`, `/cuentas/usuarios/<pk>/editar/` y `/cuentas/usuarios/<pk>/eliminar/`. Recuperación publica solicitud, enviado, confirmación con uid/token y completado. `/admin/` es administración técnica de Django, no CRUD alternativo de negocio. Las páginas históricas de inicio de Cuentas conservan sus maquetas y enlaces anteriores; sus menús ahora exponen el portal calculado bajo `/portal/`.

## Datos y restricciones

| Entidad | Contrato | Estado |
|---|---|---|
| Delegacion | Identificador, nombre obligatorio de máximo 150; duplicados permitidos; activa por defecto | Implementada |
| Cargo | Identificador, nombre obligatorio de máximo 150; duplicados permitidos; descripción opcional y activo por defecto; no concede permisos | Implementada |
| Usuario | Correo, contraseña, nombres, apellidos, rol, delegación, cargo, estado activo y versión de sesión | Implementada |
| Item | Nombre, Cargo y Delegacion protegidos, activo | Configuración por pauta; identidad histórica preservada |
| Periodo | Nombre, inicio y fin; abierto | Gestión exclusiva de Administrador |
| MetaItem | Item y Periodo protegidos; objetivo y peso positivos | Pautas por Delegado de su delegación, período abierto |
| Actividad | Funcionario, ítem, fecha y datos de atención; código único e inmutable | Registro y lista propia |
| Evidencia | Una imagen por actividad; pendiente, aprobada o rechazada | Carga protegida, decisión y corrección de foto |
| Validacion | Evidencia, verificador, resultado, motivo y fecha | Historial de decisiones agregado, no reemplazado |

MetaItem configura un ítem por período; Cargo y Delegacion se obtienen desde Item. La rama integrada valida mediante `clean()` fechas no invertidas ni solapadas, un solo período abierto, peso de 1 a 100, ausencia de otra meta para el mismo ítem/período y suma de pesos no mayor de 100 por cargo/delegación/período. Estas reglas Python no son restricciones SQL ni se ejecutan automáticamente al usar `save()`; no se acredita seguridad concurrente. Los servicios de configuración T2 revalidan actor, catálogos y período; no permiten borrar filas ni reasociar el ítem de una meta existente.

`cuentas.Usuario` es `AbstractUser` sin `username`; `email` es el identificador obligatorio, único, máximo 254, normalizado con `strip().lower()`. Django valida su sintaxis; no se agrega SMTPUTF8. Nombres y apellidos son obligatorios, hasta 150 cada uno, con recorte exterior y rechazo de blancos. La contraseña se valida con Django y se almacena como hash, conservando sus espacios.

Cada usuario tiene un rol explícito (`TextChoices`, máximo 13, sin predeterminado) y como máximo una delegación y un cargo. Ambas FK usan `PROTECT` y `related_name="usuarios"`: muchos usuarios pueden compartir catálogo. SQL exige rol permitido y FK condicionales; `save` llama a `full_clean`, normaliza y valida el estado efectivo de los guardados parciales. Correo tiene unicidad exacta y `Lower(email)` para diferencias ASCII en SQLite; no se promete unicidad Unicode universal para SQL directo. Escrituras masivas omiten validadores Python: no garantizan formato, recorte ni contraseñas.

Usuario e Item rechazan nuevas asignaciones a Cargo/Delegacion inactivos, consultando el estado persistido (no la caché de la FK). Conservan relaciones históricas aunque el catálogo se desactive; permiten editar otros datos y retirar relaciones opcionales de Usuario. Los mensajes por campo son «No se puede asignar un cargo inactivo.» y «No se puede asignar una delegación inactiva.». Formularios de Cuentas y admin de Item ofrecen activos más la relación histórica actual; una opción excluida enviada manualmente produce error de selección del formulario. Reactivar permite nuevas asignaciones. Desactivar catálogos no cambia contraseñas, sesiones ni usuarios.

La regla se aplica en `clean()` y guardados normales ORM/gestor y servicios; los guardados parciales validan solo las relaciones efectivamente escritas. Item valida en `save()` únicamente esta regla, sin ampliar la validación de otros campos ni modificar Periodo/MetaItem. Operaciones masivas y SQL directo pueden omitirla; no se agregan garantías concurrentes o multiproceso.

Las tablas principales son `cuentas_usuario`, `organizacion_delegacion` y `organizacion_cargo`, además de tablas técnicas y relaciones M2M de Django. Actividades agrega historial de decisiones en Validacion, no auditoría general de todos los módulos. Los detalles técnicos y restricciones históricos completos se conservan en el [diccionario archivado](archivo/eva2/docs/diccionario-datos.md), que no define la configuración actual.

## Roles: acuerdo no equivale a permiso implementado

| Rol fijo | Asignación | Responsabilidad acordada y disponibilidad |
|---|---|---|
| Administrador | Delegación/cargo opcionales, 0..1 cada uno | CRUD de cuentas implementado con protecciones; no autoridad irrestricta |
| Coordinador | Delegación/cargo opcionales, 0..1 cada uno | Resúmenes globales por delegación/cargo y Tubo agregado; no crea cuentas ni catálogos |
| Delegado | Una delegación obligatoria; cargo opcional | Validar evidencias, historial, asignar actividades y configurar pautas de su delegación; tablero y detalle de su equipo |
| Funcionario | Una delegación y un cargo obligatorios | Registrar actividad con imagen, listar propias, entregar evidencia asignada y corregir foto rechazada; perfil y Tubo propios |

Administrador y Coordinador tienen alcance global **solo para operaciones permitidas**; Delegado actúa en su delegación y Funcionario sobre lo asignado dentro de ella. Delegación vacía nunca concede autoridad. No hay jerarquía automática, roles editables o temporales; Cargo no concede permisos. “Asignar” no autoriza crear, editar o eliminar metas e ítems. `is_staff`, `is_superuser` y `create_superuser` son mecanismos técnicos, no roles de producto. Ocultar un menú no protege una ruta.

El CRUD de catálogos/cargos queda autorizado solo para Administradores activos; Coordinador no recibe ese permiso en esta integración. La integración autoriza pautas por Delegado, períodos por Administrador y agregados globales de consulta sin identidades. Siguen pendientes auditoría general, si el delegado elegido debe ser único por delegación y los efectos e historial de cambios de rol, delegación o cargo. No inferir permisos de esas lagunas.

## Flujo de Actividades

Los menús de Funcionario enlazan `/actividades/nueva/` y `/actividades/mis/`; los de Delegado, `/actividades/validacion/` e `/actividades/historial/`. La decisión usa `/actividades/validacion/<pk>/`. Rechazar exige motivo y permite reenviar solo la foto mediante `/actividades/evidencia/<pk>/corregir/`; no edita los textos. Una decisión sobre estado pendiente agrega historial; las pruebas de instancias obsoletas no acreditan concurrencia real en MySQL.

La búsqueda GET `/actividades/buscar/` consulta por código dentro del alcance del rol, sin ampliar permisos. Aprobar y rechazar exigen que la fecha de la actividad pertenezca actualmente a un período abierto (RN-013, CA-10); de lo contrario se rechaza la decisión sin modificar evidencia ni historial.

`/actividades/evidencia/<pk>/archivo/` entrega la imagen únicamente al dueño o Delegado de su delegación. Otros roles no acceden; objetos fuera de alcance producen 404. No servir cargas directamente con `MEDIA_URL`. Pillow valida JPG/PNG/WEBP de hasta 5 MB. El indicador `ingresa_agenda` alimenta el Tubo de consulta, no una agenda nueva de escritura. Portal calcula cumplimiento y semáforo desde evidencia aprobada, con consultas en lote y aritmética Decimal separada; no modifica las restricciones de edición, corrección ni aprobación.

## Fronteras de seguridad vigentes

- El servidor autoriza antes de buscar objetivos: anónimos y sesiones revocadas van al acceso; otros roles reciben 403 en usuarios. Servicios revalidan al actor persistido. GET no muta; escrituras y salida requieren POST y CSRF. Login rota sesión y aplica redirección segura de Django para `next`; credenciales inválidas e inactivas comparten error genérico.
- No se puede desactivar ni borrar la cuenta administrativa propia ni reducir el último Administrador activo; cambiar el rol propio exige reemplazo activo. La edición conserva privilegios técnicos. Se protegen referencias e historial administrativo de autor y objetivo (`LogEntry`); membresías técnicas no son historial. No se crea auditoría nueva.
- `version_sesion` es no editable, inicial 0. Cada transición persistida de actividad la incrementa e invalida cookies en su próxima resolución; reactivar no revive sesiones. Contraseña y versión participan en el hash incluso con claves de respaldo. No se cancelan peticiones en curso. `update`/`bulk_update` públicos rechazan actividad y versión; SQL directo no es frontera de autorización.
- Mi cuenta consulta identidad propia, sin identificador de objetivo ni edición de perfil. Cambiar contraseña exige la actual, confirmación y validadores; rechaza campos adicionales. Relee identidad y hash bajo protección de escritura; conserva y rota la sesión actual, revoca las demás sin cambiar la versión.
- Servicios y CAS de estado/versión trabajan en transacción. SQLite toma bloqueo de escritor, no de fila. Conflictos y bloqueos rechazan sin reintento ni cambios parciales (409 en CRUD). No hay versión de formulario GET/POST ni garantía multiproceso o para otros motores. Tras rollback externo, recargar instancias.

Expiración de sesión, límites de intentos y recordar sesión siguen sin adoptar. El plazo del token de recuperación no es una política de expiración de sesiones. Las pruebas históricas distinguen reglas puras, ORM/SQLite y HTTP; no prueban navegador, MySQL ni producción. Consultar [pruebas](plan-pruebas.md) y [desarrollo](desarrollo.md) para continuar sin ampliar estas garantías.
