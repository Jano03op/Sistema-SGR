# Agenda: pantallas de trabajo con el diseño de Figma

Las pantallas de trabajo de cada rol viven en `agenda/pantallas/` y se publican bajo **`/agenda/pantallas/...`** (espacio de nombres
`agenda:pantallas`). Son **archivos nuevos**: no reemplazan ninguna pantalla ni prueba del equipo. La consulta de solo lectura de
`agenda` (`/agenda/perfil/`, `/agenda/delegado/`, `/agenda/tubo/`, etc.) sigue disponible y con sus pruebas; los menús de cada rol
apuntan a las pantallas de trabajo.

El cálculo sale de `agenda.selectores` y `agenda.cumplimiento` (la misma fuente del equipo) y las operaciones de fondo son las de
Actividades (`asignar_actividad`, `Evidencia.aprobar/rechazar/corregir`) e Indicadores.

## Rutas por rol

| Rol | Pantalla | Ruta |
|---|---|---|
| Funcionario | Mi perfil (metas, cumplimiento, compromiso, pendientes) | `/agenda/pantallas/perfil/` |
| Funcionario | Registrar actividad (sin foto obligatoria; queda «En curso») | `/agenda/pantallas/actividades/nueva/` |
| Funcionario / Delegado | Mis actividades: N°, interruptor del tubo, ítem, código, evidencia, verificador, resultado y estado; Editar, Al tubo / Retirar tubo, Subir o Corregir evidencia, Desactivar | `/agenda/pantallas/actividades/` |
| Todos | El Tubo: las tareas marcadas de todos los funcionarios, con filtros | `/agenda/pantallas/tubo/` |
| Delegado | Tablero: pestañas por cargo; a la izquierda el rendimiento del cargo y a la derecha cada funcionario con su porcentaje y «Ver detalle» | `/agenda/pantallas/delegado/` |
| Delegado | Detalle de un funcionario: su pauta con el cumplimiento ponderado (también para Coordinador y Administrador) | `/agenda/pantallas/delegado/funcionario/<id>/` |
| Delegado | Ponderaciones: ítems, ponderadores (suman 100) y metas de un cargo | `/agenda/pantallas/delegado/ponderaciones/` |
| Delegado | Asignar actividad (cargo → funcionario → ítem) | `/agenda/pantallas/actividades/nueva/` |
| Delegado | Validación: cola (aprobar / rechazar con motivo) e historial | `/agenda/pantallas/delegado/validacion/` |
| Coordinador, Administrador | Delegaciones con su porcentaje | `/agenda/pantallas/delegaciones/` |
| Coordinador, Administrador | Detalle: cada cargo con sus funcionarios y su porcentaje (lista, sin árbol arrastrable) | `/agenda/pantallas/delegaciones/<id>/` |
| Administrador | Panel (enlaces a Usuarios, Delegaciones, Cargos, Períodos, Resumen y El Tubo) | `/agenda/pantallas/administrador/` |

`/agenda/pantallas/` redirige a la pantalla de inicio del rol.

## Menús

- Cabecera: marca «SGR · Municipalidad de La Serena», campana de avisos con contador, nombre con la insignia del rol e icono de salir.
- **Funcionario:** Mi perfil · Registrar actividad · Mis actividades · El Tubo · Historial de cambios.
- **Delegado:** Tablero · Ponderaciones · Asignar actividad · Mis actividades · Validación · Historial · Historial de cambios · El Tubo.
- **Coordinador:** Tablero (delegaciones) · El Tubo, más los pendientes del equipo. **Administrador:** Panel · Resumen global · El Tubo y sus mantenedores.
- «Buscar por código» ya no está en los menús (la ruta del equipo sigue existiendo).

## Estados de una actividad (se derivan de la evidencia)

**Por hacer** (asignada por un Delegado, sin evidencia) · **En curso** (propia sin evidencia, o rechazada: se ve el motivo y se corrige subiendo
otra foto) · **En revisión** (evidencia pendiente, solo lectura) · **Finalizado** (evidencia aprobada; cuenta para el cumplimiento).

## Modelos y migración

`agenda/migrations/0001_initial.py` crea tres tablas pequeñas, solo de las pantallas de trabajo:

- `DatosActividad`: si la actividad fue desactivada y la nota del funcionario al subir la foto.
- `ConfirmacionMetas`: el compromiso que confirma el funcionario (con la pauta de ese momento).
- `Aviso`: campana de avisos (evidencia por validar, aprobada o rechazada, actividad asignada).

Se alimentan con señales (`agenda/pantallas/signals.py`); ningún flujo de Actividades cambia. Al borrar un usuario o una actividad,
sus avisos, compromisos y datos extra se borran con ellos (así `crear_usuarios_demo --limpiar` no queda bloqueado).

## Decisiones que conviene revisar con el equipo

- El Tubo de las pantallas muestra las tareas marcadas de **todos** los funcionarios (también de otras delegaciones), con contacto y teléfono,
  a todos los roles. La consulta de solo lectura (`/agenda/tubo/`) sigue limitada por rol.
- Fotos (`/agenda/pantallas/evidencias/<id>/`): las ve su dueño, su Delegado, cualquiera si la actividad está en el tubo, y el Coordinador y el
  Administrador. Las fotos de `/actividades/...` siguen como las definió el equipo.
- Ponderaciones: quitar un ítem lo desactiva (conserva sus actividades) y un nombre nuevo crea otro; la pantalla `/indicadores/pautas/` sigue
  disponible pero ya no está en el menú.
- El semáforo usa los cortes del equipo (verde desde 80, ámbar desde 60); no hay umbral editable.

## Archivos del equipo que se tocaron (para el merge)

`agenda/urls.py` (2 líneas), `agenda/apps.py` (conectar señales), `agenda/models.py` y `admin.py` (estaban vacíos), `agenda/static/agenda/tema.css`
(estilos de cabecera y campana), los menús `templates/includes/nav_*.html` y `_usuario_nav.html`, y tres pruebas que fijaban los destinos de los
menús (`actividades/tests/test_navegacion.py`, `agenda/tests.py`, `organizacion/test_navegacion.py`). Todo lo demás es archivo nuevo.
