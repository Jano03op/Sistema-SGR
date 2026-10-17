# Desarrollo en equipo

Comenzar por [README](../README.md) para elegir una base segura y por [arquitectura](arquitectura.md) para datos, roles y límites. No deducir operaciones de las carpetas o menús pendientes.

## Configuración regional y entorno local

La configuración predeterminada usa español de Chile (`LANGUAGE_CODE='es-cl'`) y `America/Santiago`, con `USE_I18N` y `USE_TZ` activos. Las fechas con zona se convierten respetando el horario de verano/invierno; no usar un desfase UTC fijo. Un idioma activo temporal, como `translation.override('en')`, no cambia el idioma predeterminado.

Esta base es para desarrollo, no está lista para producción. SQLite usa `db_equipo_demo.sqlite3` por defecto; `DJANGO_DB_NAME` permite elegir otra base y las pruebas usan memoria, sin abrir datos del equipo. No se cargan archivos `.env`. Se conservan el usuario personalizado, los cuatro validadores de contraseña y los middleware de sesión, autenticación y CSRF.

Con DEBUG activo se permite una clave secreta efímera por proceso; para conservar sesiones entre reinicios locales, configurar una `DJANGO_SECRET_KEY` persistente y privada en el entorno. El correo usa consola por defecto (no entrega mensajes); SMTP requiere activación explícita con `DJANGO_MAIL_MODE=smtp` y credenciales externas, nunca versionadas.

Antes de producción, revisar `python manage.py check --deploy`: desactivar DEBUG, definir clave persistente y hosts adecuados, configurar HTTPS, redirección segura, HSTS y cookies seguras según el despliegue. Con los valores de desarrollo, el control informa `mail.E001` por el correo de consola y las advertencias `security.W004` (HSTS), `security.W008` (redirección HTTPS), `security.W012` (cookie de sesión), `security.W016` (cookie CSRF) y `security.W018` (DEBUG). Resolver esos hallazgos y planificar servidor, estáticos, base de datos, respaldos y correo real; un `check` normal sin errores no acredita seguridad de producción.

## Propiedad y unidad de trabajo

Asignar responsables antes de implementar: Organización (Delegacion/Cargo), Cuentas (identidad), Indicadores (Item/Periodo/Meta), revisión compartida de settings/URLs/contratos y pruebas/integración siguen por asignar. Joaquín creó la estructura inicial, no asume todos los módulos.

Para cada tarea basta registrar responsable, resultado y exclusiones, contrato de datos/permisos/rutas, dependencias, archivos, aceptación y evidencia con comando y salida. Explicitar acuerdos pendientes del profesor y revisor de archivos compartidos. No hace falta copiar otra plantilla: mantener una sola descripción de la tarea y su evidencia.

Entregar comportamiento con sus pruebas y documentación en una unidad revisable. Cuando haya pruebas deterministas aplicables, observar RED antes de implementar y GREEN después, preservando comportamientos anteriores; un error del ejecutor no es RED. Documentación pasiva no necesita un RED artificial. No declarar ejecutado lo planificado ni convertir una cifra histórica en evidencia nueva. Consultar el [plan](plan-pruebas.md) y las [fichas académicas](fichas-pruebas-cuentas.md).

Settings y URLs raíz requieren revisión compartida; cada aplicación propone rutas con namespace propio. No conectar menús a operaciones ficticias. Trabajar en ramas separadas y acordar quién revisa e integra cada entrega; no publicar ni integrar cambios ajenos sin coordinación. No publicar claves, bases, entornos, cachés ni DOCX. Los Markdown son la fuente versionable. La [plantilla de PR](../.github/pull_request_template.md) acompaña la entrega cuando corresponda, no exige abrir un PR en esta tarea.

## Integrar Cuentas sin duplicar sus invariantes

Cuentas posee Usuario y sus migraciones; Organización posee Delegacion y Cargo. Otras aplicaciones declaran FK con `settings.AUTH_USER_MODEL` y consultan con `get_user_model()`, no importan directamente Usuario en sus modelos. Referenciar catálogos con cadenas como `"organizacion.Delegacion"` y `"organizacion.Cargo"`; definir explícitamente la política de eliminación de cada nueva relación. Consultar identidad no concede permiso para operar.

`cuentas.contratos` es la fuente compartida, independiente de formularios, vistas y modelos:

- `CAMPOS_USUARIO`: `email`, `first_name`, `last_name`, `rol`, `delegacion`, `cargo`, `is_active`, en ese orden.
- `CAMPOS_ESTADO`: los anteriores más `password`, `version_sesion`, `is_staff`, `is_superuser`. No es una lista editable ni información para exponer al cliente.
- `estado_usuario(usuario)` captura una tupla; usa `delegacion_id` y `cargo_id` sin cargar catálogos. Capturar **antes** de modificar la instancia y conservar para editar. Los nombres en formularios siguen disponibles por compatibilidad, pero importar el contrato desde su módulo propietario.

Para mutar, reutilizar `cuentas.servicios`:

| Servicio | Contrato |
|---|---|
| `crear_usuario(actor, datos)` | Devuelve usuario; contraseña obligatoria |
| `editar_usuario(actor, usuario_id, datos, estado_original)` | Devuelve usuario; estado obsoleto produce `ConflictoUsuario`; recargar antes de reintentar |
| `eliminar_usuario(actor, usuario_id)` | Sin usuario de retorno; sujeto a protecciones administrativas e históricas |

`datos` contiene todos los campos de `CAMPOS_USUARIO`, relaciones como instancias o `None` y `is_active` booleano real. Solo admite además `contrasena1` y `contrasena2`, coincidentes. En edición, omitir ambas o dejarlas vacías conserva el hash; una nueva se valida contra identidad actualizada y normalizada. No enviar identificador, hash, privilegios, versión ni instantánea como datos editables.

Los servicios exigen actor autenticado, activo y Administrador persistido; no confiar en atributos antiguos o falsificados. No sustituirlos por `save`, gestores, formularios, `update` o SQL directo. Se perderían protecciones de último administrador, referencias y sesiones. Otras aplicaciones necesitan políticas propias, no heredan permiso del CRUD. Mi cuenta tiene un servicio separado para contraseña propia: no reutilizar el guarda exclusivo de Administrador ni ampliar sus campos.

## Integración de Organización con Cuentas

Se integró `origin/feature/organizacion_indicadores` en `feature/cierre-cuentas`. Los conflictos eran dos definiciones incompatibles de los mismos catálogos y de su migración inicial:

- Se conserva `CatalogoIdentidad`: nombre normalizado, obligatorio, máximo 150 y sin unicidad. No se adoptan el límite de 100 ni `unique=True` de la rama entrante.
- Se mantiene intacta `organizacion.0001_initial`. `0002_campos_mantenimiento` agrega `Delegacion.activa`, `Cargo.activo` (ambos verdaderos inicialmente) y `Cargo.descripcion` opcional. No se recrean tablas ni usuarios.
- Se incorporan rutas, formularios y listados de Organización. Las diez vistas exigen sesión y rol Administrador activo, sin depender de `is_staff` o `is_superuser`. Anónimos van al login y otros roles reciben 403.
- El navbar de Administrador enlaza Delegaciones y Cargos con los listados de Organización; los demás roles no incorporan esos destinos y los menús pendientes conservan sus marcadores.
- Activar/desactivar exige POST y CSRF; no elimina registros ni referencias de Cuentas. Desactivar un catálogo no desactiva sus usuarios ni cambia sus asignaciones.
- Se incorporan modelos, migración inicial y admin técnico de Indicadores. No se implementan permisos ni rutas nuevas de negocio para Indicadores.

### Asignaciones a catálogos inactivos

Cuentas e Item bloquean nuevas relaciones con cargos/delegaciones inactivos, incluso con una FK previamente cargada como activa. Conservan la relación histórica al editar otros datos; Usuario permite quitar relaciones opcionales. Reactivar habilita asignaciones nuevas. Los selectores muestran activos más la relación persistida actual, nunca inactivos nuevos. Los errores del modelo son «No se puede asignar un cargo inactivo.» y «No se puede asignar una delegación inactiva.»; los formularios rechazan opciones fuera del selector con error de selección, sin guardar.

Reutilizar `organizacion.validadores`: consultar estado persistido y respetar `update_fields`. Los servicios de Cuentas conservan autorización/transacciones y sesiones existentes. Item valida solo asignaciones en `save()`, sin imponer `full_clean()` a campos ajenos. No cambia Periodo/MetaItem, no requiere migración ni reescribe datos. `bulk_create`, `bulk_update`, `update` y SQL pueden eludir esta regla Python; no hay garantía concurrente nueva ni multiproceso.

### Aplicar y verificar

Esta integración no ejecuta migraciones sobre la base local. Antes de actualizar una base existente, detené el servidor y respaldá la base elegida. Con el entorno virtual activo y `DJANGO_DB_NAME` apuntando explícitamente a esa base:

```bash
python manage.py migrate --plan
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Las pruebas usan una base efímera: comprueban permisos HTTP, formularios, cambios de estado sin borrado, nombres de 150 caracteres y duplicados, además de migrar registros históricos preservando sus identificadores y referencias de usuarios. Verifican que rechazar POST sin token CSRF o con token inválido deja las filas intactas; activar/desactivar con token válido conserva los registros completos de las cuentas, sus FK y todos los demás campos de los catálogos. No equivalen a pruebas de navegador, MySQL o producción. Los equipos que ya aplicaron la migración inicial alternativa de Organización deben reconciliar su esquema antes de migrar: compartir el nombre `0001_initial` no acredita compartir sus columnas o restricciones; no usar `--fake` como solución automática.

## Migraciones y autenticación

Cada aplicación mantiene sus modelos y migraciones. No copiar tablas, reescribir migraciones compartidas ni editar las de otro propietario sin coordinación. Para nuevas referencias a Usuario revisar `migrations.swappable_dependency(settings.AUTH_USER_MODEL)` y la dependencia generada hacia Organización cuando haya catálogos.

Cadena vigente: `organizacion.0001_initial` sin dependencias; `cuentas.0001_initial` depende de ella y de `auth.0012_alter_user_first_name_max_length`; después `cuentas.0002_usuario_version_sesion` y `cuentas.0003_renombrar_superadmin_administrador`. No cambiar esa cadena para integrar otro módulo. La 0003 convierte solo `Superadmin` en `Administrador`, preservando los demás datos, y es reversible. Una transición autorizada requiere detener procesos y escrituras y usar código compatible en ida y vuelta; no hay compatibilidad simultánea de ambos valores. Su prueba histórica es en memoria, no autorización para migrar bases locales.

Conservar `AUTH_USER_MODEL`, hash de contraseña, validadores, CSRF y revocación existentes. `create_user` rechaza privilegios y banderas ambiguas; `create_superuser` exige rol explícito y ambas banderas técnicas verdaderas, sin inferir Administrador. `REQUIRED_FIELDS` incluye nombres, apellidos y rol; el asistente no solicita FK condicionales de Delegado/Funcionario. Para crear el primer Administrador usar el procedimiento aislado del README, no relajar el contrato.

## Catálogos y demostración

Migrar una base nueva no crea muestras ni usuarios. Administrador y Coordinador funcionan sin catálogos; Delegado exige delegación y Funcionario ambas relaciones. Los formularios consultan querysets actuales y avisan si faltan requisitos sin ocultar roles, aceptar avisos como POST o debilitar validaciones.

En una **base nueva de desarrollo elegida explícitamente**, `preparar_catalogos_demo --confirmar-demo` es optativo y requiere DEBUG. Crea o reutiliza una coincidencia exacta de `Delegación de demostración` y `Cargo de demostración`, sin cuentas ni sobrescrituras. Ante duplicados aborta sin elegir arbitrariamente; revisa ambas muestras antes de escribir y revierte si falla. Si faltan tablas, revisar base y migraciones: no las ejecuta automáticamente. No invocar concurrentemente: los nombres no son únicos. DEBUG no es frontera global de seguridad ni convierte esto en semilla de producción.

Después, un Administrador puede crear cuentas ficticias propias por el CRUD, con contraseñas privadas y asignaciones válidas. No hay fixtures ni comando para reproducir los accesos locales de otra persona. Coordinador sigue sin CRUD de Organización. Funcionario y Delegado acceden desde sus menús al flujo de Actividades descrito a continuación.

## Actividades: integración remota en verificación

Indicadores ya está en `main`: no esperar otro merge ni repetir el cherry-pick histórico. Actividades depende de sus ítems y períodos y conserva las restricciones de asignación a catálogos inactivos.

- Funcionario: registrar actividad y foto en `/actividades/nueva/`, listar propias en `/actividades/mis/` y reenviar solo la foto rechazada en `/actividades/evidencia/<pk>/corregir/`.
- Delegado activo: cola `/actividades/validacion/`, decisión `/actividades/validacion/<pk>/` e historial `/actividades/historial/`, limitados a su delegación; no puede autovalidar.
- Ambos menús ofrecen «Buscar por código»: `actividades:buscar_codigo`, GET `/actividades/buscar/`. Funcionario consulta solo actividades propias; Delegado activo, las de su delegación. Anónimo requiere acceso; Coordinador y Administrador reciben 403. Código ajeno e inexistente no revelan diferencias de existencia.
- Imagen: `/actividades/evidencia/<pk>/archivo/` exige dueño o Delegado de la delegación. No publicar `MEDIA_ROOT` mediante el servidor web ni añadir rutas públicas de media. Pillow es dependencia declarada; se admiten JPG/PNG/WEBP hasta 5 MB.

Las escrituras conservan POST y CSRF. Ambas decisiones comprueban el período abierto en el resolvedor compartido; sin período abierto para la fecha responden HTTP 409 con «El período de esta actividad está cerrado.», sin cambiar metadatos, historial ni bytes de evidencia. Esto no impone restricciones nuevas a cancelar o corregir. Se conserva la escritura condicional sobre pendiente y el historial transaccional. La corrección reclama el estado rechazado persistido; un conflicto HTTP se informa con 409 sin sobrescribir una decisión. Rechazar exige motivo; corregir devuelve la evidencia a pendiente sin editar textos de la actividad. Coordinador/Administrador no adquieren acceso a fotos ni validación. Agenda, cumplimiento y semáforo quedan fuera; `ingresa_agenda` no conecta un flujo de agenda. Consultar [pruebas](plan-pruebas.md) para evidencia HTTP, no visual ni productiva.

## Próximas integraciones

- Cuentas: acordar políticas de autenticación y permisos nuevos, sin eludir servicios.
- Organización: CRUD y activación/desactivación integrados para Administradores activos; acordar antes de ampliar permisos. No presumir nombres únicos.
- Indicadores: modelos y administración técnica integrados; acordar permisos, operaciones y cierre de configuración antes de conectar rutas de negocio.
- Actividades: verificación independiente y recorrido HTTP completados sobre copia aislada, con solo sus migraciones 0001/0002; ocho tablas y ocho usuarios preservados, hash de la base original intacto. La regresión persistida pasa (1 prueba); las 344 pruebas globales de `30cb096` son históricas. La suite final pasó 345 pruebas (84,500 s, salida 0), dejando la entrega verificada para integración local en `main`, sin push. Ver evidencia y límites en [plan de pruebas](plan-pruebas.md). No migrar la base del equipo por esta guía.
- Agenda y puntuación: acordar alcance antes de implementar; siguen sin conectarse.
- Actividades remoto: incorpora búsqueda GET por código en `/actividades/buscar/`, limitada al alcance del rol, y bloqueo de aprobación/rechazo si la fecha no pertenece actualmente a un período abierto (RN-013, CA-10). Ver [trazabilidad](trazabilidad-actividades.md). Ambos menús enlazan la búsqueda; Agenda sigue sin conectarse. La aprobación local anterior corresponde solo a `03a42ba`; la verificación integral y la aprobación nativa de la integración actual siguen pendientes. La evidencia de navegador aún no está disponible; HTTP no acredita visual, MySQL ni producción.

Verificar siempre autorización en servidor para actor válido, anónimo y otro rol/delegación; un inicio protegido no acredita autorización por operación. Registrar bloqueos y pendientes sin inventar garantías. El [archivo](archivo/eva2/README-indice.md) conserva contratos extensos y evidencia anterior como contexto, no como instrucciones vigentes.
