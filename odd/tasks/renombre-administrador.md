# Renombre del rol Administrador

## Objetivo y alcance autorizado

Cambiar el nombre de negocio y el valor persistido de Superadmin a Administrador, conservando cuentas, permisos y protecciones. El usuario autorizó el renombre y pidió continuar el desarrollo. La definición de responsabilidades ya está actualizada en `docs/roles-permisos.md` y debe conservarse.

No implementar operaciones de Coordinador, Delegado o Funcionario, migrar bases locales, modificar migraciones anteriores, crear cuentas ni publicar cambios. La revisión de identidad `review-b9b0160386cfa976` sigue pendiente; no reiniciarla ni alterar su candidato congelado.

## Ruta y entrega

- Base: `6db6163`, rama `feature/cuentas`.
- Ruta: delegada directa; preparación de escritura y cambio multiarquivo.
- Previsión orientativa: 350–550 líneas propias modificadas, incluidas pruebas y documentación. No comprimir ni omitir cobertura para cumplir un contador.
- Estrategia: `ask-on-risk`, resuelta por el usuario como `feature-branch-chain` («Cadena en feature/cuentas»). Conservar esta unidad coherente con sus pruebas y migración, sin separación artificial por tamaño. No se autoriza push ni PR.
- Engram: falló al inicio; el espejo completo se guardó y leyó de vuelta posteriormente. Mantenerlo sincronizado con este archivo.

## Tareas y aceptación

- [x] R1 — Renombrar rol, auxiliares y plantillas, agregar migración reversible y pruebas; conservar permisos, cuentas, referencias y protecciones administrativas. Cierre funcional en `dc8d5cb`; revisión pendiente, sin aprobación.

R1 exige que Administrador sea el valor vigente, que Superadmin se transforme exclusivamente en la migración de datos, y que las cuatro opciones de rol sigan siendo únicas y fijas. Ampliar el campo a 13 caracteres. Conservar `is_superuser`, `is_staff`, `create_superuser` y demás identificadores de Django.

La migración debe retirar el check de rol, ampliar el campo, transformar datos usando modelos históricos y la conexión seleccionada, y restablecer el check. Su reversión debe conservar los datos. No reescribir `0001_initial` ni `0002_usuario_version_sesion`.

## Verificación

- TDD aplicable: observar RED con casos del nuevo rol antes del cambio funcional; luego GREEN y refactorización proporcional.
- Todas las pruebas Django con `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`; no usar `--keepdb` ni migrar la SQLite local.
- Migración: comprobar ida y vuelta, cantidad de cuentas, contraseñas, referencias, estados, banderas y versiones de sesión.
- Comandos: suites focalizadas, `python manage.py test --verbosity 1`, `python manage.py check`, `python manage.py makemigrations --check --dry-run` y comprobación de formato acotada.
- Normalización antes de las comprobaciones finales. El padre repetirá una comprobación del escritor y evaluará riesgo; no atribuir aprobación nativa a pruebas funcionales.

## Progreso y siguiente paso

Mapeo de solo lectura completado: Administrador requiere 13 caracteres y los formularios heredan las opciones del modelo. El documento previo de roles es un cambio autorizado que se conservó.

- RED observado: `python manage.py test cuentas.test_permisos --verbosity 1`, diez pruebas y cinco fallos de aserción, sin errores.
- Implementados enum, auxiliares, referencias de plantillas y etiquetas; migración `0003_renombrar_superadmin_administrador` escrita a mano, de 50 líneas, sin modificar las anteriores.
- Pruebas de migración verifican seis cuentas de distintos roles, vigencias y banderas, campos completos, claves foráneas, relaciones M2M, versiones de sesión y autores de `LogEntry`. Ida modifica solo el rol; vuelta restituye la instantánea.
- Verificación focalizada: 75 pruebas de migración, permisos, acceso y CRUD aprobadas. `check` sin incidencias; migraciones sin cambios.
- Primer intento completo agotó 300 segundos. Un intento completo posterior ejecutó 176 pruebas y detectó un caso negativo obsoleto fuera del perímetro inicial. El padre amplió únicamente `cuentas/test_formularios_usuario.py`; se cambió el valor inválido a `Superadmin` sin debilitar aserciones.
- Verificación final tras esa corrección: 18 pruebas de formularios aprobadas, `check` sin incidencias, migraciones sin cambios y 176 pruebas completas aprobadas en 65,957 segundos. Comprobación de formato y lectura del caso corregido aprobadas. No hubo cambios de código posteriores.
- Padre: lectura completa de la migración y repetición de `python manage.py check` en memoria, sin incidencias.
- Recuento del escritor, sin la definición de roles previa: 496 líneas propias brutas (375 inserciones y 121 eliminaciones), aproximadamente 436 con detección de renombrados. La migración escrita a mano se incluye; no es salida generada.
- Límites: comprobaciones sobre SQLite en memoria; MySQL, despliegue y otros motores no verificados. No se aplicaron migraciones locales ni se publicaron cambios. La futura aplicación requiere detener escrituras y procesos antiguos durante el cambio.
- Evaluación nativa del candidato preparado: `medium`, `executable_change` en la migración; `review_due=true`, `slice_budget_reached`, 25 rutas y 594 líneas contabilizadas por la herramienta. No existe aprobación de revisión.
- El usuario eligió cadena en `feature/cuentas`; no concedió publicación ni integración. Commit funcional `dc8d5cb` (`refactor(cuentas): rename product role to administrador`), sin push. Una unidad coherente; futuras entregas y sus límites no están publicadas.
- Evaluación posterior al commit desde la frontera no revisada `49537a4`: `medium`, revisión debida por presupuesto, 43 rutas y 3995 líneas. La frontera no avanza porque no hay aprobación.
- Se ejecutó literalmente el STATUS devuelto. Previsión parcial: paso 1, tipo `collect`, motivo `intended_untracked_selection_required`; requiere seleccionar los no versionados previstos. El resultado solicita `external.select_intended_untracked` para los dos archivos de `.atl/`, operación no disponible entre las herramientas activas. No se inventó selección ni START y no se inició otra transacción.
- Identidad del candidato de ese preflight: `sha256:2cbe7113bd44354cc6166059df06412a9a9db99cdd358873b22da64285534c2a`; árbol candidato `f8d5c2bfefa69847c0e3f7eef575e69333da2583`. La revisión antigua se conserva pendiente e intacta.
- Siguiente paso: resolver la selección nativa antes de afirmar aprobación. La aplicación de la migración a una base local y cualquier publicación necesitan autorización adicional. Las operaciones nuevas de los otros roles no se implementaron en esta unidad.
