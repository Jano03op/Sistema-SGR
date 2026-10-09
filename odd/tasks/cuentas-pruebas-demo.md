# Pruebas de Cuentas y accesos de demostración

## Objetivo y autorización

Organizar las pruebas de Cuentas en `cuentas/tests/` y preparar accesos de Funcionario, Delegado y Coordinador en `db_equipo_demo.sqlite3`, con una clave sencilla compartida exclusivamente para la demostración y referencias válidas de delegación y cargo.

El usuario autorizó explícitamente ese destino y los datos de demo. La base ya existe, tiene tres usuarios y un registro de cada catálogo, y las migraciones de Cuentas hasta `0003` y Organización `0001` están aplicadas. Los correos propuestos de ejemplo no coinciden con cuentas existentes. No sobrescribir usuarios, contraseñas ni catálogos existentes.

## Límites

No abrir otras bases locales ni cambiar permisos, modelos o migraciones. No subir SQLite, secretos ni contraseñas al repositorio o Engram. No crear un Administrador adicional, implementar otros módulos ni modificar la revisión anterior. Los nuevos accesos solo permiten las operaciones realmente implementadas para cada rol. El usuario autorizó posteriormente actualizar la guía, hacer commit y publicar la fuente en la rama actual; no autorizó merge, PR ni push forzado.

## Ruta y entrega

- Base: `44a9dcd`, rama `feature/cuentas`.
- Cadena en `feature/cuentas`, según la decisión previa del usuario. Push autorizado posteriormente a `origin` (`https://github.com/Jano03op/Sistema-SGR.git`) con la cuenta acordada `Jano03op`; sin PR, merge ni force.
- P1: escritor delegado por traslado multiarquivo y corrección de imports relativos. Previsión de 50–120 líneas propias; el traslado no equivale a reescribir miles de líneas de pruebas.
- P2: trabajador de ejecución separado, limitado a la base autorizada. Su cierre se registra en un commit de evidencia sin incluir la base ni credenciales.
- Espejo completo: Engram, tema `odd/cuentas-pruebas-demo/tasks`.

## Tareas

- [x] P1 — Trasladar los nueve módulos a un paquete `cuentas/tests/`, actualizar imports y etiquetas de pruebas vigentes, y conservar los 202 casos y sus resultados. Cierre funcional en `be95d93`; revisión pendiente.
- [x] P2 — Preparar o reutilizar referencias de catálogo inequívocas y agregar los tres accesos de demo; verificar autenticación sin modificar los registros anteriores. Datos verificados y evidencia registrada en `b9e9964`.
- [x] P3 — Actualizar la guía de integración y README, verificar que no se publican datos locales ni credenciales, registrar un commit y publicar `feature/cuentas` en el destino autorizado. Commit documental `1805ca5` publicado y confirmado.

## Aceptación y comprobaciones

P1 es una reorganización estructural: no corresponde un RED artificial ni alterar aserciones. Comparar descubrimiento y ejecución antes y después, preservar clases y métodos y crear un `__init__.py` vacío, sin reexportaciones que dupliquen pruebas. Mantener Organización y los documentos ODD históricos sin cambios.

Todas las pruebas de P1 usan `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`. Comandos: `python manage.py test cuentas.tests --verbosity 1`, `python manage.py test --verbosity 1`, `python manage.py check`, `python manage.py makemigrations --check --dry-run` y formato acotado. Normalización antes de las comprobaciones finales.

P2 usa únicamente `db_equipo_demo.sqlite3`, con DEBUG activo. No requiere aplicar migraciones ya existentes. Usar gestores y validadores, contraseñas almacenadas como hash, una transacción para las altas y comprobación de colisiones antes de escribir. Conservar datos anteriores y detenerse ante ambigüedades. No prometer seguridad de producción por utilizar una clave compartida sencilla.

Verificar vigencia, roles y relaciones obligatorias, ausencia de privilegios técnicos nuevos, contraseña válida y acceso autenticado. La clave se comunica al usuario, no se registra en artefactos ni memoria. Si se crean sesiones de comprobación, cerrarlas sin tocar sesiones anteriores.

## Progreso y siguiente paso

Mapeo de nueve traslados e imports completado. La inspección inicial de la base autorizada fue de solo lectura. Iniciar P1; preparar datos únicamente después de cerrar y verificar la reorganización.

### Evidencia de P1

- Comparación AST de los nueve módulos aprobada, normalizando solo los 16 imports relativos modificados. Clases, métodos, fixtures, auxiliares y limpieza de migraciones permanecen idénticos.
- Baseline completo: 202 pruebas aprobadas en 125,597 segundos. Después del traslado: 187 pruebas de Cuentas aprobadas en 108,863 segundos y 202 completas en 103,286 segundos. Descubrimiento con identificadores únicos, sin módulos antiguos ni duplicados.
- `check` sin incidencias, migraciones sin cambios y formato sin errores. Padre repitió `check` en memoria, sin incidencias.
- Cambio propio: 50 líneas de imports y documentación, más el seguimiento. El movimiento de archivos no se considera reescritura del contenido; `__init__.py` está vacío.
- Commit `be95d93` (`refactor(cuentas): group account tests in package`), sin push. Evaluación aislada `medium`, revisión debida por presupuesto; Go contabiliza los movimientos como rutas eliminadas/agregadas. Evaluación acumulada desde `49537a4`: 56 rutas, 4810 líneas, `medium`, revisión debida por presupuesto.
- STATUS exacto devuelto: previsión parcial, paso 1 `collect`, motivo `intended_untracked_selection_required`; solicita la operación no disponible `external.select_intended_untracked` para `.atl/`. Preflight `sha256:15762e4e2e8ae30fcfc39cafa1c9958293ff8bf34fc50b55571d4223e3ca0b7a`, árbol `0d58a28bf1813dc15a673f57e68bfff0e9fb085e`. No se inventó selección ni START y no existe aprobación.
- Siguiente paso: P2, limitado a la base local explícitamente autorizada y sin sobrescribir datos existentes.

### Evidencia de P2

- Altas confirmadas en una transacción sobre `db_equipo_demo.sqlite3`: `funcionario@example.com` (Funcionario, id 4), `delegado@example.com` (Delegado, id 5) y `coordinador@example.com` (Coordinador, id 6). Todas vigentes, sin banderas staff/superuser ni grupos o permisos explícitos nuevos.
- Se reutilizaron sin modificaciones la delegación de demostración id 1 y el cargo de demostración id 1. Funcionario tiene ambas referencias; Delegado tiene delegación; Coordinador no requiere esas referencias.
- Se validó la clave compartida de demo con los validadores existentes, hash almacenado, `check_password` y autenticación real. No se registra la clave en este documento, archivos ni memoria.
- Para las tres cuentas: login HTTP con CSRF activo, redirección 302 y acceso 200 al inicio con identidad y rol esperados; rotación CSRF y logout POST comprobados. Tras logout, el inicio vuelve a redirigir y la sesión temporal se elimina.
- Preservación observada por el trabajador: usuarios 3→6; delegaciones 1→1; cargos 1→1; sesiones anteriores 2→2, intactas. Comparación en memoria de las filas anteriores de las doce tablas de aplicación sin diferencias. No se imprimieron perfiles, hashes ni sesiones anteriores.
- Padre: comprobación independiente de solo lectura de los tres perfiles nuevos, vigencias, banderas y referencias; conteos 6/1/1/2 y `foreign_key_check` sin errores.
- Un supuesto inicial sobre el nombre de una migración se corrigió en lectura antes de escribir. No hubo fallos pendientes de autenticación ni verificación. No se ejecutaron migraciones, servidores o cambios de fuente; la base y sus auxiliares permanecen ignorados por Git.
- La contraseña simple compartida solo es para esta demostración local. No atribuir seguridad de producción ni funcionalidades de otros módulos al éxito del login. Registro de P2 en `b9e9964` (`chore(cuentas): record authorized demo account setup`), sin incluir la base ni credenciales.
- Evaluación nativa del registro documental desde P1: `passive`, `non_executable_only`, una ruta y 23 líneas, sin revisión debida. Esta evaluación solo describe el archivo de evidencia, no evalúa los datos locales ignorados. La revisión anterior de código sigue pendiente, sin aprobación.

### Próximo paso

Iniciar el servidor seleccionando `db_equipo_demo.sqlite3` con DEBUG activo e ingresar por `/login/` con los accesos comunicados al usuario. La clave se mantiene fuera de la documentación y memoria; no utilizar esos accesos en producción ni publicar la base.

### Preparación de P3

- Autorización explícita del usuario: actualizar documento, commit y push. Destino y rama verificados mediante configuración local de Git; no cambiar `main`.
- Ruta delegada directa: preparación de escritura y dos documentos relacionados. Previsión de 40–100 líneas propias; contenido pasivo, sin cambios de comportamiento ni RED artificial.
- Actualizar `docs/integracion-cuentas.md` y `README.md` con el paquete de pruebas, la base de demo seleccionada y los accesos ficticios. Explicar que esos registros solo existen localmente y no aparecen automáticamente al clonar; las contraseñas se comparten fuera de Git.
- Comprobaciones: lectura estructural, enlaces y comandos consistentes, formato acotado y escaneo del contenido a publicar. No repetir artificialmente la suite funcional por un cambio solo documental. Mantener la revisión nativa pendiente, sin atribuir aprobación a la publicación.

### Verificación de P3 antes de publicar

- README y guía de integración actualizados: carpeta `cuentas/tests/`, base local seleccionada, preparación de una instalación nueva y tres accesos ficticios locales. Se aclara que clonar la fuente no distribuye SQLite ni crea esas cuentas automáticamente.
- Lectura estructural y enlaces internos aprobados; formato sin errores. Los resultados de 187 pruebas de Cuentas y 202 completas se presentan como evidencia observada anteriormente, no como una ejecución nueva de esta tarea documental.
- Escaneo local del historial no publicado y los cambios actuales: sin la clave compartida de demo ni bases SQLite, archivos de entorno privados o claves identificados en el contenido a publicar. Las contraseñas se mantienen fuera de los documentos.
- Evaluación del candidato documental: `passive`, `non_executable_only`, sin revisión debida. La revisión anterior del código sigue pendiente, sin aprobación; el push autorizado no sustituye esa revisión.
- Commit documental `1805ca5` (`docs(cuentas): update team integration and demo guide`). Push normal confirmado por Git a `https://github.com/Jano03op/Sistema-SGR.git`, nueva rama remota `feature/cuentas`, con seguimiento local configurado. El HEAD publicado y `origin/feature/cuentas` coinciden en `1805ca5ae41acec00b4827439f09fd74ef7b2b53` al confirmar la operación.
- Solo se publicó la fuente en la rama de trabajo: sin force, PR, merge ni actualización de `main`. `.atl/` permanece sin seguimiento, SQLite ignorado y la revisión nativa del código pendiente, sin aprobación. Los integrantes deben preparar sus propias bases locales siguiendo README y la guía.
