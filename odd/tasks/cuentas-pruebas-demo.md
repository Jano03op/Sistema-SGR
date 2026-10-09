# Pruebas de Cuentas y accesos de demostración

## Objetivo y autorización

Organizar las pruebas de Cuentas en `cuentas/tests/` y preparar accesos de Funcionario, Delegado y Coordinador en `db_equipo_demo.sqlite3`, con una clave sencilla compartida exclusivamente para la demostración y referencias válidas de delegación y cargo.

El usuario autorizó explícitamente ese destino y los datos de demo. La base ya existe, tiene tres usuarios y un registro de cada catálogo, y las migraciones de Cuentas hasta `0003` y Organización `0001` están aplicadas. Los correos propuestos de ejemplo no coinciden con cuentas existentes. No sobrescribir usuarios, contraseñas ni catálogos existentes.

## Límites

No abrir otras bases locales ni cambiar permisos, modelos o migraciones. No subir SQLite, secretos ni contraseñas al repositorio o Engram. No crear un Administrador adicional, implementar otros módulos, publicar cambios ni modificar la revisión anterior. Los nuevos accesos solo permiten las operaciones realmente implementadas para cada rol.

## Ruta y entrega

- Base: `44a9dcd`, rama `feature/cuentas`.
- Cadena en `feature/cuentas`, según la decisión previa del usuario; sin push ni PR.
- P1: escritor delegado por traslado multiarquivo y corrección de imports relativos. Previsión de 50–120 líneas propias; el traslado no equivale a reescribir miles de líneas de pruebas.
- P2: trabajador de ejecución separado, limitado a la base autorizada. Su cierre se registra en un commit de evidencia sin incluir la base ni credenciales.
- Espejo completo: Engram, tema `odd/cuentas-pruebas-demo/tasks`.

## Tareas

- [ ] P1 — Trasladar los nueve módulos a un paquete `cuentas/tests/`, actualizar imports y etiquetas de pruebas vigentes, y conservar los 202 casos y sus resultados.
- [ ] P2 — Preparar o reutilizar referencias de catálogo inequívocas y agregar los tres accesos de demo; verificar autenticación sin modificar los registros anteriores.

## Aceptación y comprobaciones

P1 es una reorganización estructural: no corresponde un RED artificial ni alterar aserciones. Comparar descubrimiento y ejecución antes y después, preservar clases y métodos y crear un `__init__.py` vacío, sin reexportaciones que dupliquen pruebas. Mantener Organización y los documentos ODD históricos sin cambios.

Todas las pruebas de P1 usan `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`. Comandos: `python manage.py test cuentas.tests --verbosity 1`, `python manage.py test --verbosity 1`, `python manage.py check`, `python manage.py makemigrations --check --dry-run` y formato acotado. Normalización antes de las comprobaciones finales.

P2 usa únicamente `db_equipo_demo.sqlite3`, con DEBUG activo. No requiere aplicar migraciones ya existentes. Usar gestores y validadores, contraseñas almacenadas como hash, una transacción para las altas y comprobación de colisiones antes de escribir. Conservar datos anteriores y detenerse ante ambigüedades. No prometer seguridad de producción por utilizar una clave compartida sencilla.

Verificar vigencia, roles y relaciones obligatorias, ausencia de privilegios técnicos nuevos, contraseña válida y acceso autenticado. La clave se comunica al usuario, no se registra en artefactos ni memoria. Si se crean sesiones de comprobación, cerrarlas sin tocar sesiones anteriores.

## Progreso y siguiente paso

Mapeo de nueve traslados e imports completado. La inspección inicial de la base autorizada fue de solo lectura. Iniciar P1; preparar datos únicamente después de cerrar y verificar la reorganización.
