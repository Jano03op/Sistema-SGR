# Usuarios de demostración

Datos ficticios para recorrer cada rol mientras el sistema está en pruebas. **No es para producción**: el comando solo corre con
`DEBUG` activo y se niega a usar la base compartida del equipo (`db_equipo_demo.sqlite3`).

## Preparar una base de prueba (PowerShell)

```powershell
$env:DJANGO_DEBUG = '1'
$env:DJANGO_DB_NAME = 'db_sgr.sqlite3'        # base propia: NO usar db_equipo_demo.sqlite3
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py crear_usuarios_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`--limpiar` reinicia los datos de demostración y `--por-cargo N` cambia cuántos funcionarios hay por cargo y delegación
(6 por defecto: 324 funcionarios). Crea 6 delegaciones, 9 cargos, el trimestre vigente, la pauta de cada cargo, actividades con
evidencias aprobadas, pendientes y rechazadas, actividades «Por hacer», tareas a futuro en el tubo, el historial de cambios,
avisos del Delegado y compromisos confirmados.

## Contraseña

Todas las cuentas (Administrador, Coordinador, Delegados y Funcionarios) usan la **misma contraseña predefinida: `Sgr_Demo2026v2`**.
Ya no se genera una aleatoria en cada ejecución. Es una contraseña conocida: úsela solo con datos ficticios.

- Para otra contraseña: `--clave OtraClave_2026x` (debe cumplir las reglas del proyecto; se valida antes de escribir nada).
- Si el sistema queda accesible desde internet, cambie la contraseña o apague la instancia al terminar la demostración.

## Cuentas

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
| Funcionario (cargo Rural) | Avenida del Mar | `funcionario.avenida.del.mar@sgr.demo` |
| Funcionario (cargo Rural) | Centro | `funcionario.centro@sgr.demo` |
| Funcionario (cargo Rural) | La Antena | `funcionario.la.antena@sgr.demo` |
| Funcionario (cargo Rural) | Las Compañías | `funcionario.las.companias@sgr.demo` |
| Funcionario (cargo Rural) | La Pampa | `funcionario.la.pampa@sgr.demo` |
| Funcionario (cargo Rural) | Rural | `funcionario.rural@sgr.demo` |

Los demás funcionarios usan `<nombre>.<apellidos>.<n>@sgr.demo` (se ven en Usuarios, con el Administrador). El Administrador de la demo
no es superusuario de Django: use la pantalla Usuarios, no `/admin/`.

## Correos reales para probar «Recuperar contraseña»

Tres cuentas pueden llevar un correo real en vez del `@sgr.demo`, para recibir el correo de recuperación:

```powershell
.\.venv\Scripts\python.exe manage.py crear_usuarios_demo --limpiar `
  --correo-coordinador coordinacion@ejemplo.cl `
  --correo-delegado delegacion@ejemplo.cl `
  --correo-funcionario funcionario@ejemplo.cl
```

| Opción | Cuenta que reemplaza |
|---|---|
| `--correo-coordinador` | `coordinador@sgr.demo` |
| `--correo-delegado` | `delegado.centro@sgr.demo` (Delegado de Centro) |
| `--correo-funcionario` | `funcionario.centro@sgr.demo` (Funcionario de Centro · Rural) |

- Mantienen su rol, delegación, cargo y la misma contraseña predefinida; el Administrador sigue siendo `administrador@sgr.demo`.
- Deben ser correos válidos, distintos entre sí y no `@sgr.demo`.
- Esas cuentas ya no son del dominio demo: al usar `--limpiar` **repita los mismos `--correo-...`**; sin ellos el comando se niega
  (los toma por datos ajenos) y no borra nada.
- Los correos de recuperación salen por la consola salvo que se active el envío real:

```powershell
$env:DJANGO_MAIL_MODE = 'smtp'
$env:DJANGO_SMTP_USER = 'cuenta@gmail.com'
$env:DJANGO_SMTP_PASSWORD = '<contraseña de aplicación>'   # no la contraseña normal de la cuenta
```

  Por omisión usa `smtp.gmail.com` puerto 587; se cambia con `DJANGO_SMTP_HOST` y `DJANGO_SMTP_PORT`. No suba esas credenciales a Git.

## Qué ve cada rol

| Rol | Menú |
|---|---|
| Funcionario | Mi perfil, Registrar actividad, Mis actividades, El Tubo, Historial de cambios |
| Delegado | Tablero, Ponderaciones, **Funcionarios** (crear, editar, desactivar y reactivar), Asignar actividad, Mis actividades, Validación, Historial, Historial de cambios, El Tubo |
| Coordinador | Tablero (delegaciones con su porcentaje), **Usuarios** y **Delegaciones** (CRUD), El Tubo |
| Administrador | Panel, Resumen global, El Tubo, Delegaciones, Cargos, Usuarios, Ítems, Metas, Períodos |

Detalle en [agenda: pantallas de trabajo](agenda-figma.md) y [gestión de usuarios](gestion-usuarios.md).

## Cuando se despliegue con una base real (phpMyAdmin / MySQL)

Este comando no se usa fuera de pruebas. Si las cuentas se cargan directamente en la base, la contraseña de cada usuario debe guardarse
como **hash de Django**, no en texto. Se genera con `python manage.py shell -c "from django.contrib.auth.hashers import make_password;
print(make_password('la-clave'))"`, o se deja a cada persona crear la suya con «Recuperar contraseña».
