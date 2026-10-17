# Diccionario de datos: identidad y propuestas EVA 2

Usuario, Delegacion y Cargo tienen modelos y migraciones iniciales nuevas. Esta unidad no aplica migraciones sobre datos locales: las tablas se verifican en SQLite de pruebas en memoria. Item, Periodo y Meta siguen siendo propuestas, no modelos implementados.

Las tres tablas principales del dominio implementado son `cuentas_usuario`, `organizacion_delegacion` y `organizacion_cargo`. Esto no excluye tablas técnicas de Django ni relaciones M2M de autenticación. La preparación del equipo no agrega tablas, campos ni migraciones.

## Entidades y reglas

| Entidad | Datos | Estado y regla |
|---|---|---|
| Delegacion | Identificador, nombre | Implementado: nombre obligatorio de hasta 150 caracteres, sin unicidad de nombre |
| Cargo | Identificador, nombre | Implementado: nombre obligatorio de hasta 150 caracteres; no concede permisos |
| Usuario | Correo, contraseña, nombres, apellidos, rol, delegación, cargo, estado activo, versión de sesión | Implementado: identidad, acceso básico y CRUD exclusivo de Administrador activo |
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

### Catálogos como prerrequisito de demostración

Una instalación con migraciones aplicadas puede tener catálogos vacíos: las migraciones no crean muestras. Administrador y Coordinador siguen utilizables; Delegado requiere una delegación y Funcionario ambos catálogos. Los formularios informan los requisitos faltantes sin relajar estas reglas.

`preparar_catalogos_demo --confirmar-demo`, únicamente con DEBUG activo, crea o reutiliza `Delegación de demostración` y `Cargo de demostración`. Son registros ficticios optativos, no valores predeterminados del negocio. No crea usuarios ni sobrescribe catálogos; ante coincidencias exactas duplicadas aborta sin elegir una arbitrariamente. Una ejecución fallida revierte sus escrituras. No ejecutarlo concurrentemente: no existe unicidad de nombres para garantizar ese caso. Véase [integración](integracion-cuentas.md) y el procedimiento manual del README; no se ejecutó preparación sobre bases locales en esta entrega.

## Usuario: contrato de negocio aprobado

| Dato | Decisión aprobada | Límite o asunto pendiente |
|---|---|---|
| Correo (`email`) | Obligatorio, único e identificador de acceso; máximo 254 caracteres | Dirección completa con `strip().lower()` antes de validar; límites de escrituras directas abajo |
| Contraseña (`password`) | Los gestores validan con Django y almacenan el hash mediante `set_password` | No asignar texto plano al campo; el acceso conserva los espacios de la contraseña |
| Nombres y apellidos (`first_name`, `last_name`) | Obligatorios, hasta 150 caracteres cada uno; espacios externos eliminados | Se rechazan valores vacíos o compuestos solo por espacios |
| Rol (`rol`) | Exactamente uno, obligatorio: Administrador, Coordinador, Delegado o Funcionario | `TextChoices`, máximo 13 caracteres, sin valor predeterminado; restricción SQL del conjunto permitido |
| Delegación | Exactamente una para Delegado y Funcionario; opcional para Administrador y Coordinador | Cambios de asignación y conservación de historial por acordar |
| Cargo | Exactamente uno para Funcionario; opcional para los demás roles | Cambios de cargo y conservación de historial por acordar |
| Estado activo (`is_active`) | Admite `True` o `False` explícitos; el backend estándar deniega cuentas inactivas | Cada transición persistida incrementa la versión; una reactivación no revive cookies anteriores |
| Versión de sesión (`version_sesion`) | `PositiveBigIntegerField`, inicial 0, persistida y no editable | Participa en el hash de sesión junto con la contraseña; el llamador no controla su valor |

El rol es una clasificación fija del producto, no un catálogo editable ni una asignación temporal. Cargo representa el puesto laboral y no concede permisos por sí mismo.

### Obligatoriedad y alcance por rol

| Rol | Delegación | Cargo | Alcance de negocio |
|---|---|---|---|
| Administrador | Opcional, 0..1 | Opcional, 0..1 | Global únicamente para operaciones permitidas a su rol |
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
- Para revocación, `ConsultaUsuario.update` y `bulk_update` rechazan públicamente `is_active` y `version_sesion`. Otros campos conservan su comportamiento masivo anterior. Los métodos internos y SQL directo pueden eludir la política de aplicación: no son una frontera de autorización.
- Python `lower` normaliza Unicode en las direcciones admitidas por Django. SQLite `lower` no ofrece la misma cobertura: las escrituras directas no tienen una garantía universal de unicidad Unicode. Django acepta dominios Unicode, pero rechaza partes locales como `ána`; no se añade soporte SMTPUTF8.

### Migraciones y datos locales

`organizacion.0001_initial` crea Cargo y Delegacion sin dependencias. `cuentas.0001_initial` crea Usuario y depende de esa migración y de `auth.0012_alter_user_first_name_max_length`. El gestor y las cuatro restricciones de Usuario quedan registrados en la migración inicial.

`cuentas.0002_usuario_version_sesion` agrega únicamente la versión no editable, con valor inicial 0. No modifica ni copia la migración inicial.

`cuentas.0003_renombrar_superadmin_administrador` retira `usuario_rol_valido`, amplía `rol` de 11 a 13 caracteres, transforma únicamente `Superadmin` en `Administrador` y restablece el check con los cuatro valores vigentes. Usa modelos históricos y la conexión seleccionada; la actualización no ejecuta el guardado vivo ni modifica contraseñas, banderas, referencias o versiones. La reversión retira el nuevo check antes de restaurar datos, longitud y check anterior. Las demás restricciones y las migraciones anteriores se conservan.

Esta migración está disponible; su estado en bases locales no se inspecciona ni modifica en esta entrega. Para una transición posterior autorizada se deben detener procesos y escrituras: el código antiguo y el vigente no aceptan ambos valores simultáneamente. La prueba de conservación y reversión utiliza SQLite en memoria, no MySQL.

La base nueva predeterminada es `db_identidad.sqlite3`; se acepta `DJANGO_DB_NAME=:memory:`. La configuración rechaza la ruta del `db.sqlite3` anterior. Las migraciones se generan de nuevo y las pruebas las aplican únicamente en memoria; no se inspeccionan, reinician ni migran datos anteriores.

### Decisiones pendientes fuera de esta unidad

| Tema | Pendiente |
|---|---|
| Autenticación para producción | Expiración, límites de intentos, recordar sesión y revisión de seguridad; no adoptados en el acceso básico |
| Cambios de asignación | Historial, auditoría y efectos sobre sesiones y permisos |
| Primer administrador | Procedimiento manual documentado en README, no ejecutado; sin rol implícito |
| Datos existentes | Cualquier transición futura exige diseño y autorización separados |
| Operaciones | Solo CRUD de usuarios implementado; CRUD de catálogos y otros módulos pendiente |

El alcance EVA 2 conserva las seis entidades; solo las tres de identidad se implementan aquí. Esta documentación no autoriza operaciones sobre datos locales.

### Garantía acotada de revocación

`_get_session_auth_hash(secret=None)` incorpora contraseña y versión y conserva la integración con claves de respaldo de Django. `save` lee el estado persistido, valida los campos efectivos y realiza una escritura CAS condicionada por versión y estado. La actualización restante ocurre en la misma transacción: un fallo posterior revierte ambas escrituras. Los valores de versión manipulados se sustituyen por el autoritativo; un estado obsoleto no se reactiva implícitamente mediante un guardado completo.

Un conflicto sin fila coincidente se rechaza con `ValidationError`; un error de bloqueo de SQLite también aborta, sin reintento automático. Las pruebas deterministas no acreditan concurrencia multiproceso ni cancelación de peticiones en curso. Tras un rollback externo hay que recargar la instancia antes de reutilizarla, porque Django no revierte automáticamente sus atributos en memoria.

## Bajas y protección

Las FK de Usuario a Cargo y Delegacion usan `PROTECT`: su borrado mediante ORM falla si están referenciados. Los catálogos sin referencias pueden borrarse. La respuesta de formularios y HTTP ante esa protección queda pendiente.

Un usuario sin referencias protegidas o históricas puede borrarse físicamente; desactivarlo no equivale a eliminarlo. El servicio impide borrar cuentas que aparecen como autor (`LogEntry.user`, cuya FK usa CASCADE) o como objetivo administrativo (`content_type` de Usuario y `object_id`). No se crean tablas ficticias ni nuevas filas de auditoría del producto. Las membresías técnicas de grupos y permisos pueden eliminarse en cascada; no son historial de negocio. Un `ProtectedError` futuro se presenta sin detalles internos.

### Escrituras de usuarios mediante servicios

Los formularios solo exponen correo, nombres, apellidos, rol, delegación, cargo, estado activo y dos entradas de contraseña. No aceptan hash, identificador, versión de sesión ni privilegios técnicos. La edición conserva los indicadores técnicos existentes y valida las referencias condicionales T1. Ambos campos de contraseña vacíos conservan el hash; una contraseña nueva se valida frente a la identidad actualizada y normalizada.

El servicio lee nuevamente el actor persistido antes de mutar. Protege la baja propia y la disponibilidad de al menos un Administrador activo. En SQLite toma el bloqueo de escritor antes de leer estos guardas dentro de una transacción. Un estado original diferente entre la lectura del POST y la escritura produce conflicto y rollback; no se incorpora una versión de formulario entre GET y POST ni se promete detectar toda edición de navegador obsoleta. El CAS de estado y versión T2 permanece intacto.

Eliminar invalida la identidad en la siguiente petición autenticada. Desactivar y reactivar incrementa la versión con las reglas T2. Cambiar la contraseña propia mantiene la sesión actual mediante `update_session_auth_hash`, que rota la clave de sesión; cookies previas y otras sesiones pierden acceso.

No se agregan modelos ni migraciones en T3. La protección no cubre SQL directo ni mutaciones ajenas a estos servicios. La carrera observada en memoria usa conexiones SQLite concurrentes de un proceso; no demuestra concurrencia multiproceso ni una garantía universal para otros motores.


## Actividades, evidencias y validaciones (app `actividades`)

Implementado en la rama `feature/Actividades`. Depende de `indicadores.Item` e `indicadores.Periodo`, que aún no están integrados a `main`. Las tablas son `actividades_actividad`, `actividades_evidencia` y `actividades_validacion`.

| Entidad | Datos | Estado y regla |
|---|---|---|
| Actividad | Identificador, funcionario, ítem, fecha, descripción, acción, contacto, teléfono, ingresa a agenda, código, creada en | Implementado: la registra solo un Funcionario; el ítem debe estar activo y ser de su cargo y su delegación; la fecha debe caer en un período abierto |
| Evidencia | Identificador, actividad, archivo, estado, observación, validador, validada en, subida en | Implementado: una por actividad; estados pendiente, aprobada o rechazada; solo una aprobada aporta al avance |
| Validacion | Identificador, evidencia, verificador, resultado, observación, registrada en | Implementado: historial solo de agregado; no se edita ni se elimina |

### Actividad

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `funcionario` | FK a Usuario | Sí | Debe tener rol Funcionario. `PROTECT` |
| `item` | FK a `indicadores.Item` | Sí | Activo y del mismo cargo y delegación del funcionario. `PROTECT` |
| `fecha` | Fecha | Sí | Debe estar dentro de un período abierto |
| `descripcion` | Texto | Sí | No puede quedar vacía ni solo con espacios |
| `accion` | Texto | No | Acción ejecutada |
| `contacto` | Texto, 150 | No | Nombre o referencia del contacto (dato ficticio en pruebas) |
| `telefono` | Texto, 20 | No | `+` opcional y de 8 a 15 dígitos o espacios |
| `ingresa_agenda` | Booleano | No (falso) | Marca de ingreso a la agenda colectiva; hoy no genera compromiso |
| `codigo` | Texto, 20 | Automático | `ACT-AAAA-NNNNNN` (año de la fecha e identificador con ceros). Único e inmutable; no editable |
| `creada_en` | Fecha y hora | Automático | Se fija al crear |

### Evidencia

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `actividad` | Uno a uno con Actividad | Sí | Una evidencia por actividad. `PROTECT` |
| `archivo` | Imagen | Sí | JPG, PNG o WEBP, máximo 5 MB. Se guarda bajo `MEDIA_ROOT/evidencias/` y no tiene dirección pública |
| `estado` | Texto, 10 | Sí (pendiente) | `pendiente`, `aprobada` o `rechazada` |
| `observacion` | Texto | No | Motivo del rechazo; obligatorio al rechazar |
| `validador` | FK a Usuario | No | Vacío hasta que se resuelve. `PROTECT` |
| `validada_en` | Fecha y hora | No | Se fija al aprobar o rechazar |
| `subida_en` | Fecha y hora | Automático | Se fija al crear |

### Validacion

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `evidencia` | FK a Evidencia | Sí | `PROTECT` |
| `verificador` | FK a Usuario | Sí | Delegado que decidió. `PROTECT` |
| `resultado` | Texto, 10 | Sí | `aprobada` o `rechazada`. La base no restringe el conjunto: lo garantiza el código |
| `observacion` | Texto | No | Motivo, vacío al aprobar |
| `registrada_en` | Fecha y hora | Automático | Se fija al crear |

### Relaciones

- `Actividad -> Usuario`: un Funcionario puede tener muchas actividades.
- `Actividad -> Item`: un ítem puede tener muchas actividades.
- `Evidencia -> Actividad`: relación uno a uno.
- `Validacion -> Evidencia`: una evidencia puede acumular varias decisiones; una rechazada que se corrige conserva el rechazo en el historial.
- `Validacion -> Usuario` y `Evidencia -> Usuario` (validador): el Delegado que decidió.
- Todas las claves foráneas usan `PROTECT`: no se puede eliminar un usuario, ítem, actividad o evidencia con registros dependientes. Para dar de baja a un usuario con actividades se desactiva su cuenta.

### Reglas de validación y acceso

- Solo valida el Delegado activo de la misma delegación que el funcionario; su rol y estado se releen desde la base en cada decisión.
- Rechazar exige motivo. Una evidencia ya resuelta no se vuelve a aprobar ni rechazar.
- Una evidencia rechazada puede corregirla su dueño reenviando la foto; vuelve a pendiente.
- Solo las actividades con evidencia aprobada cuentan para el avance: `Actividad.aprobadas_de(funcionario, item, periodo)`.
- La foto la entrega una vista con permiso (su dueño o el Delegado de la delegación). Fuera de ese alcance responde 404.

### Decisiones pendientes de actividades

- Formato oficial de teléfono y conservación de los datos de contacto.
- Si Coordinador y Administrador deben ver las evidencias.
- Retención y eliminación segura de fotos, y antivirus (RNF-017).
- Atención social con hasta tres gestiones (RF-015) y vínculo con la agenda.
- Auditoría general de cambios más allá del historial de validaciones.

