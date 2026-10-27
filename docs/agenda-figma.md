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
- **Coordinador:** Tablero (delegaciones) · El Tubo, más los pendientes del equipo.
- **Administrador:** Panel · Resumen global · El Tubo · Delegaciones · Cargos · Usuarios · Ítems · Metas · Períodos (los mantenedores son del equipo).
- «Buscar por código» ya no está en los menús (la ruta del equipo sigue existiendo).

## El Tubo: solo tareas a futuro

El tubo es para tareas que **no se pueden hacer hoy**: requieren tiempo o contactar a más personas (por ejemplo, pedir tres lomos de toro en
una avenida exige hablar con constructores). Lo que se hace el mismo día (por ejemplo, ir a una junta de vecinos) no va al tubo.

- Una actividad solo puede marcarse para el tubo si su **fecha es posterior a hoy** (zona horaria America/Santiago). Vale al registrar, al
  asignar (Delegado), al editar y con el interruptor de Mis actividades.
- En el formulario, el interruptor se desactiva solo mientras la fecha sea hoy o anterior, y explica por qué. El servidor lo vuelve a validar.
- **Retirar** una tarea del tubo siempre se puede. Una tarea que ya estaba en el tubo conserva su marca aunque su fecha llegue, y puede
  editarse sin tocar la fecha.
- La regla vive en las pantallas de la agenda (`agenda/pantallas/servicios.py`, `es_futura` y `_validar_tubo`). **No** está en el modelo
  de Actividades: el formulario del equipo (`/actividades/nueva/`, que ya no está en los menús) y la consulta `/agenda/tubo/` no la aplican.
  Si el equipo quiere la regla en todo el sistema, hay que agregarla en `Actividad.clean` y ajustar sus pruebas.
- Los datos de demostración marcan para el tubo solo tareas con fecha futura dentro del período abierto.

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

- **Cálculo:** el cumplimiento es **del funcionario**, como exige la Guía del proyecto (RF-022: el avance se cuenta «por ítem, funcionario,
  delegación y período»; RF-024: «total ponderado personal»; HU-06 y HU-08: cada funcionario ve su avance y el Delegado, el desempeño
  individual y grupal). La meta guardada es la del cargo en la delegación; la **meta individual** es ese objetivo dividido entre el
  personal activo del cargo (`agenda.cumplimiento.meta_individual`). Cada ítem se topa en 100 % antes de ponderar y los agregados
  (cargo, delegación) son el promedio de los totales individuales. Dos funcionarios del mismo cargo pueden tener resultados distintos.
  Las pantallas de Metas y Ponderaciones muestran, a propósito, el avance del **cargo completo** contra la meta del cargo.
- **Ponderaciones y Metas:** `/indicadores/metas/` e `/indicadores/items/` son el mantenedor del equipo (Delegado y Administrador). La pantalla
  Ponderaciones de la agenda guarda ítems, ponderadores y metas por su cuenta (quitar un ítem lo desactiva; un nombre nuevo crea otro ítem) con las
  validaciones del modelo. Conviene que el equipo decida si conviven o si Ponderaciones pasa a llamar a su servicio de metas.
- Después del login se entra por `/cuentas/inicio/` (el inicio de cada rol, del equipo); desde su menú se llega a estas pantallas.

## Archivos del equipo que se tocaron (para el merge)

`agenda/urls.py` (2 líneas), `agenda/apps.py` (conectar señales), `agenda/models.py` y `admin.py` (estaban vacíos), `agenda/static/agenda/tema.css`
(el tema claro pasa a ser el del Figma y se agregan los estilos de cabecera y campana; el tema oscuro y las alertas del equipo se conservan),
`agenda/management/commands/crear_usuarios_demo.py` (contraseña predefinida y correos reales opcionales), los menús `templates/includes/nav_*.html`,
y las pruebas que fijaban los menús, el modelo de la agenda y la contraseña aleatoria (`actividades/tests/test_navegacion.py`, `agenda/tests.py`,
`agenda/test_complementos.py`, `organizacion/test_navegacion.py`). Todo lo demás es archivo nuevo.
