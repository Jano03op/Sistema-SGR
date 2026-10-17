# Fichas de pruebas — Cuentas

Borrador parcial del plan docente para SGR_nuevo: únicamente los dos casos prioritarios detallados del módulo Cuentas. Los demás casos se registrarán en la matriz resumen, sin ampliar sus fichas.

Referencia del código: rama `main`, commit `d96e9a79c9e2137a7b821d44d37e113bfa6966ae`. Estas fichas no acreditan el comportamiento de otras ramas ni de la futura aplicación integrada.

**Clasificación técnica:** ambos casos son pruebas de integración HTTP con el cliente de Django, sesiones y SQLite efímero; no son pruebas unitarias puras. Se conserva el formato de ficha docente sin presentar estas comprobaciones como unidades aisladas. Las pruebas de reglas puras existentes se distinguen en [el registro técnico de pruebas](plan-pruebas.md).

## Ficha 1 — Acceso con credenciales válidas

| Campo | Detalle |
|---|---|
| ID Caso de Prueba | CP-LOGIN-001 |
| Módulo | Cuentas |
| Unidad a probar (función/método/componente) | Componente de acceso: `cuentas.views.VistaDeAcceso` y su formulario, mediante `POST /login/`. |
| Nombre de la prueba | Acceso válido con correo normalizado. |
| Objetivo | Verificar que una cuenta activa puede autenticarse con su contraseña exacta aunque el correo recibido tenga mayúsculas y espacios exteriores. |
| Precondiciones | Aplicación configurada con sus migraciones en SQLite en memoria. Cliente Django sin sesión autenticada. Cuenta activa de prueba con correo `ana@example.com`, contraseña `Faro!Bruma-73_Cauce`, nombres `Ana`, apellidos `Pérez` y rol `Coordinador`. |
| Datos de entrada | Método: `POST`. Ruta: `/login/`. Campo `username`: `  ANA@EXAMPLE.COM  ` (dos espacios a cada lado). Campo `password`: `Faro!Bruma-73_Cauce`. Credenciales ficticias exclusivas de prueba. |
| Pasos | 1. Crear la cuenta de prueba en la base efímera.<br>2. Enviar las credenciales al acceso usando el cliente Django.<br>3. Inspeccionar el código HTTP y el destino de redirección sin seguirla.<br>4. Consultar la sesión del cliente y comparar su identidad con la cuenta creada. |
| Resultado esperado | HTTP `302` con redirección a `/cuentas/inicio/`. La sesión contiene `_auth_user_id` igual a la clave primaria de la cuenta, convertida a texto. |
| Resultado obtenido | La prueba dirigida pasó: se verificaron HTTP `302`, redirección a `/cuentas/inicio/` e identidad de la cuenta en `_auth_user_id`. |
| Estado | Aprobado en ejecución automatizada. |
| Responsable | Por completar por el equipo. |
| Fecha ejecución | Por completar con la fecha real de ejecución. |
| Observaciones | Evidencia automatizada observada: `cuentas.tests.test_acceso.AccesoBasicoTests.test_correo_normalizado_autentica_y_redirige_al_inicio`. La contraseña no se recorta. El cliente no exige CSRF en este caso y no sigue la redirección; esta ficha no acredita CSRF, renderizado del inicio ni ejecución en navegador. El hasher MD5 está limitado a la clase de prueba para acelerar su ejecución y no representa la configuración criptográfica de la aplicación. |

## Ficha 2 — Rechazo de administración de usuarios sin rol autorizado

| Campo | Detalle |
|---|---|
| ID Caso de Prueba | CP-CUENTAS-002 |
| Módulo | Cuentas |
| Unidad a probar (función/método/componente) | Guarda `cuentas.views.solo_administrador`, que utiliza `cuentas.permisos.exigir_administrador`, aplicado a las vistas del CRUD de usuarios. |
| Nombre de la prueba | Denegar el CRUD de usuarios a roles distintos de Administrador. |
| Objetivo | Verificar que Coordinador, Delegado y Funcionario reciben una denegación, incluso si falsifican el rol almacenado en sesión e intentan acceder a una cuenta inexistente. |
| Precondiciones | Aplicación configurada con sus migraciones en SQLite en memoria. Cuentas activas para cada rol evaluado. Delegación y cargo de prueba para las asignaciones requeridas: Delegado tiene delegación; Funcionario tiene delegación y cargo. Existe una cuenta objetivo de prueba para construir las rutas. |
| Datos de entrada | Roles: `Coordinador`, `Delegado` y `Funcionario`. Sesión manipulada con `rol="Administrador"`. Métodos `GET` y `POST` sobre `/cuentas/usuarios/`, `/cuentas/usuarios/nuevo/`, `/cuentas/usuarios/999999/editar/` y `/cuentas/usuarios/999999/eliminar/`. El identificador `999999` no corresponde a una cuenta de la base efímera. POST sin datos. |
| Pasos | 1. Crear las cuentas y los catálogos de prueba.<br>2. Para cada rol, establecer una sesión autenticada mediante `force_login`.<br>3. Guardar en sesión el valor falsificado `rol="Administrador"`.<br>4. Solicitar cada ruta mediante GET y POST; usar el identificador inexistente en edición y eliminación.<br>5. Comprobar el código de cada respuesta. |
| Resultado esperado | Las 24 combinaciones (3 roles × 4 rutas × 2 métodos) responden HTTP `403`. El valor de rol falsificado no concede acceso. Edición y eliminación responden `403`, no `404`, aun con el objetivo inexistente. |
| Resultado obtenido | La prueba dirigida pasó: las 24 combinaciones respondieron HTTP `403`, incluidos los accesos con rol falsificado y objetivo inexistente. |
| Estado | Aprobado en ejecución automatizada. |
| Responsable | Por completar por el equipo. |
| Fecha ejecución | Por completar con la fecha real de ejecución. |
| Observaciones | Evidencia automatizada observada: `cuentas.tests.test_crud_usuarios.PruebasCrudUsuarios.test_otros_roles_reciben_403_incluso_con_objeto_inexistente`. La prueba verifica respuestas HTTP; no compara el estado persistido antes y después. `force_login` evita el formulario de acceso, por lo que no acredita credenciales ni CSRF. La ausencia de cambios en datos y la autorización del servicio tienen pruebas separadas y no se atribuyen a esta ficha. |

## Evidencia de ejecución dirigida

Comando reproducible desde la raíz, usando el entorno virtual disponible en Windows y SQLite en memoria:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:DJANGO_DB_NAME=':memory:'
.\.venv\Scripts\python.exe manage.py test cuentas.tests.test_acceso.AccesoBasicoTests.test_correo_normalizado_autentica_y_redirige_al_inicio cuentas.tests.test_crud_usuarios.PruebasCrudUsuarios.test_otros_roles_reciben_403_incluso_con_objeto_inexistente --noinput --verbosity 2
```

Resultado observado: **2 métodos ejecutados en 0,203 s; ambos `ok`; resumen `OK`; código de salida `0`**. Django informó `System check identified no issues (0 silenced).` La base de pruebas en memoria se creó y destruyó durante esta ejecución. Las 24 combinaciones de la segunda ficha son subcasos de un único método, no 24 métodos adicionales. El resultado anterior de 216 pruebas de Cuentas no se utiliza por sí solo para completar el resultado individual de estas fichas.

Responsable y fecha quedan pendientes de identificación y registro por el equipo; no se deducen del usuario del sistema ni de fechas presentes en archivos.
