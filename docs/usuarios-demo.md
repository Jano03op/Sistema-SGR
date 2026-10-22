# Usuarios de demostración

Datos ficticios para recorrer cada rol. **Solo para desarrollo**; no usar con datos reales.

## Preparar una base de prueba (PowerShell)

```powershell
$env:DJANGO_DB_NAME = 'db_agenda.sqlite3'     # base propia: NO usar db_equipo_demo.sqlite3
$env:DJANGO_DEBUG = '1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py crear_usuarios_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

El comando exige `DEBUG=True`, una base vacía exclusiva o una demostración existente, y rechaza siempre
`db_equipo_demo.sqlite3`. Rechaza datos mixtos antes de escribir o limpiar, incluso catálogos o períodos
preexistentes sin usuarios. Los correos `@sgr.demo` y los nombres de catálogos de esta demo son reservados;
no los use para datos reales. `--forzar` sigue reconocido por compatibilidad, pero no omite ninguna protección.

`--limpiar` reinicia únicamente las filas de demostración; no elimina archivos multimedia existentes.
Cada generación crea una imagen con nombre exclusivo, sin sobrescribir archivos. Los archivos de generaciones
anteriores se conservan. `--por-cargo N` exige un entero mayor que cero (6 por defecto: 324 funcionarios).
Sin `--limpiar`, una demo existente produce una advertencia y no cambia datos ni archivos.
No requiere `makemigrations`: la migración `actividades/0004_cambioactividad` ya viene incluida.

Crea 6 delegaciones, 9 cargos, el trimestre vigente (abierto), la pauta de cada cargo, actividades con evidencias
aprobadas, pendientes y rechazadas, actividades asignadas por el Delegado sin entregar y el historial de cambios.

## Cuentas

Cada generación imprime una contraseña aleatoria fuerte para **todas** las cuentas. Guárdela en privado:
no comparta la salida ni la incluya en capturas, registros o repositorios. Un reinicio genera otra contraseña.
El Administrador conserva su rol de aplicación, sin permisos técnicos Django (`is_staff` ni `is_superuser`);
use la pantalla Usuarios, no `/admin/`, para consultar funcionarios.

Para una demostración con una contraseña conocida por quien presenta, indíquela al crear las cuentas:

```powershell
python manage.py crear_usuarios_demo --clave SGRDEMO_2026v1
```

Sirve para los cuatro roles. Debe cumplir las reglas del proyecto (se valida antes de escribir) y queda en el historial de la
terminal: úsela solo con datos ficticios y no en un servidor al que acceda gente ajena a la demostración. Sin `--clave`, la
contraseña sigue siendo aleatoria.

| Rol | Delegación | Correo |
|---|---|---|
| Administrador | — | `administrador@sgr.demo` |
| Coordinador | — | `coordinador@sgr.demo` |
| Delegado | Avenida del Mar | `delegado.avenida.del.mar@sgr.demo` |
| Delegado | Centro | `delegado.centro@sgr.demo` |
| Delegado | La Antena | `delegado.la.antena@sgr.demo` |
| Delegado | Las Compañías | `delegado.las.companias@sgr.demo` |
| Delegado | La Pampa | `delegado.la.pampa@sgr.demo` |
| Delegado | Rural | `delegado.rural@sgr.demo` |
| Funcionario | Avenida del Mar (cargo Rural) | `funcionario.avenida.del.mar@sgr.demo` |
| Funcionario | Centro (cargo Rural) | `funcionario.centro@sgr.demo` |
| Funcionario | La Antena (cargo Rural) | `funcionario.la.antena@sgr.demo` |
| Funcionario | Las Compañías (cargo Rural) | `funcionario.las.companias@sgr.demo` |
| Funcionario | La Pampa (cargo Rural) | `funcionario.la.pampa@sgr.demo` |
| Funcionario | Rural (cargo Rural) | `funcionario.rural@sgr.demo` |

Los demás funcionarios usan `<nombre>.<apellidos>.<n>@sgr.demo` (se ven en Usuarios, con el Administrador).

## Qué ve cada rol

| Rol | Pantallas |
|---|---|
| Funcionario | Mi perfil, Registrar actividad, Mis actividades, El Tubo, Historial de cambios |
| Delegado | Tablero, Ponderaciones, Asignar actividad, Mis actividades, Validación, Historial, Historial de cambios, El Tubo |
| Coordinador | Tablero (delegaciones con su porcentaje) y El Tubo |
| Administrador | Panel, Resumen global, El Tubo, Delegaciones, Cargos, Usuarios, Períodos |

Detalle en [agenda: pantallas de trabajo](agenda-figma.md).

El selector **Claro / Oscuro** está en la barra superior (y en la landing y el login).
