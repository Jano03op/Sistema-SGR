# Sistema de Gestión de Resultados (SGR)

Aplicación Django para gestionar usuarios, delegaciones, metas, actividades y evidencias. Agenda muestra resultados según el rol. **Proyecto de desarrollo; no está preparado para producción.**

- Guía del equipo: [Markdown](docs/guia-equipo.md) · [Word para compartir](docs/guia-equipo.docx).
- [Requisitos de octubre de 2026](docs/requerimientos-octubre-2026.md): implementados el [límite diario](docs/cupo-diario.md), acciones del Tubo, [cierre semanal](docs/ingreso-funcionario.md) y [tope del 120% por ítem](docs/limite-cumplimiento.md). Decisión adicional de puntaje y demás ampliaciones pendientes.
- Beneficios para infancias: registro de regalos por festividad con control de duplicado entre delegaciones, asignación, entrega, puntaje confirmado y [riesgo de datos de menores](docs/beneficios-festividades.md).
- Evaluación 2: [informe actualizado](docs/evaluacion-2/informe.md) · [matriz de veinte dimensiones](docs/evaluacion-2/matriz-cumplimiento.md) · [arquitectura 4+1](docs/evaluacion-2/arquitectura.md). AWS y ampliación del Tubo pendientes.
- [Plan de pruebas — Evaluación 2](docs/evaluacion-2/plan-pruebas.md): dos fichas por aplicación y matriz del resto.
- Evaluación 3: [rúbrica y evidencias](docs/evaluacion-3/rubrica.md) · [selección funcional](docs/evaluacion-3/seleccion-funcional.md) · [integración sobre la base actualizada](docs/evaluacion-3/integracion-base-actualizada.md), con sus pruebas y límites.

## Preparar un clon nuevo (PowerShell)

Requiere Python 3.12 o superior compatible con `requirements.txt`. Para un clon nuevo sin datos, este bloque crea una base aislada explícita; no usarlo para reiniciar la base local compartida.
Sgr2026.Clave!
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DJANGO_DB_NAME = Join-Path (Get-Location).Path 'db_practica_nueva.sqlite3'
if (Test-Path -LiteralPath $env:DJANGO_DB_NAME) { throw 'Seleccione una base nueva.' }
$env:DJANGO_SECRET_KEY = (.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DJANGO_DEBUG = '1'
$env:DJANGO_ALLOWED_HOSTS = 'localhost,127.0.0.1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser --email administrador@example.com --first_name Nombre --last_name Apellido --rol Administrador
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Ejecutar paso a paso y detenerse si alguno falla. El asistente solicita una contraseña privada. Conservar la clave generada fuera del repositorio para reutilizarla al reiniciar.

Abrir <http://127.0.0.1:8000/login/>. Crear delegaciones, cargos y usuarios desde el panel del Administrador.

## Volver a iniciar

Por defecto se usa una sola `db_agenda.sqlite3` poblada en la raíz del clon principal, también desde sus worktrees. Las credenciales locales se guardan únicamente en `CREDENCIALES_LOCALES.md` ignorado en esa misma raíz; no están en la documentación versionada. Ver [base local](docs/base-local.md).

Para usar esa base, quitar cualquier override anterior y conservar la clave de sesión configurada. No ejecutar otra vez el bloque de creación.

```powershell
Remove-Item Env:DJANGO_DB_NAME -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

No ejecutar preparación de datos ni migraciones sobre una base compartida sin coordinarlo. Git no distribuye SQLite ni cuentas.

## Verificar cambios

En otra terminal, separada del servidor:

```powershell
$env:DJANGO_DB_NAME = ':memory:'
$env:DJANGO_DEBUG = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test --verbosity 1
```

Las pruebas usan una base efímera. No usar `--keepdb` para este recorrido.
En Windows, iniciar el intérprete con `PYTHONUTF8=1` evita que las pruebas decodifiquen
mensajes de subprocesos UTF-8 como texto de la página de códigos local. `PYTHONIOENCODING`
por sí sola no configura esa decodificación.

## Configuración importante

- No se cargan archivos `.env` automáticamente; usar variables del proceso.
- `DJANGO_DB_NAME` prevalece sobre la base única `db_agenda.sqlite3` del clon principal. Sin Git se usa la raíz del proyecto. No usar la antigua `db.sqlite3`.
- Sin `DJANGO_SECRET_KEY`, desarrollo genera una clave temporal: reiniciar invalida sesiones.
- El correo sale por consola por defecto. SMTP requiere configuración privada; ver la guía.
- No subir bases, contraseñas, fotos privadas, claves ni `.venv/` a Git.
