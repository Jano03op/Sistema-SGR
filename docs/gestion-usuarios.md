# Gestión de usuarios y delegaciones por Coordinador y Delegado

El Administrador conserva su CRUD de usuarios (`/cuentas/usuarios/`) sin cambios. El Coordinador y el Delegado tienen una pantalla propia,
con las mismas operaciones pero acotadas a su ámbito, en `/cuentas/gestion/usuarios/`.

| Rol | Qué ve | Qué puede hacer | Qué no puede |
|---|---|---|---|
| Administrador | Todas las cuentas | Crear, editar, eliminar y cambiar el estado, con sus protecciones (último Administrador, cuenta propia) | — |
| Coordinador | Todas las cuentas **menos las de Administrador** | Crear Coordinadores, Delegados y Funcionarios; editar; desactivar y reactivar; **eliminar** cuando no tiene historial | Crear o ascender a Administrador, ver o tocar cuentas de Administrador, desactivarse o eliminarse a sí mismo |
| Delegado | Solo los **Funcionarios de su delegación** | Crear, editar, **desactivar y reactivar** a su equipo (rol Funcionario y su delegación quedan fijos) | **Eliminar**, ver o tocar otras delegaciones u otros roles |
| Funcionario | — | — | Acceso a estas pantallas (403) |

- Fuera del ámbito, una cuenta **no existe** para quien consulta (responde 404); un rol sin autoridad recibe 403.
- Cada escritura se serializa y vuelve a comprobar la autoridad y el ámbito del actor (`cuentas/gestion.py`), además del formulario: una
  petición manipulada (otro rol, otra delegación) se rechaza.
- Desactivar revoca la sesión de la cuenta; reactivar exige que su delegación y su cargo sigan activos.
- Menús: el Coordinador ve **Usuarios** y **Delegaciones**; el Delegado, **Funcionarios**.

## Delegaciones

El Coordinador administra el catálogo de **delegaciones** igual que el Administrador: listar, crear, editar, desactivar y activar (con
confirmación; las delegaciones no se borran físicamente). Los **cargos** siguen siendo solo del Administrador.

## Mi cuenta

La pantalla se rehízo: tarjeta de perfil con avatar de iniciales, nombre, rol y correo; los datos de la cuenta en tarjetas (nombre, correo,
rol, delegación y cargo, con «Sin asignar» cuando no hay) y la tarjeta para cambiar la contraseña, apiladas en una sola columna en pantallas
pequeñas. Estilos en `agenda/static/agenda/tema.css` (claro y oscuro).

## Dónde está el código

`cuentas/permisos.py` (política), `cuentas/gestion.py` (servicios), `cuentas/formularios_gestion.py`, `cuentas/views_gestion.py`, plantillas
`templates/cuentas/gestion_*.html` y pruebas en `cuentas/tests/test_gestion_usuarios.py`. Para delegaciones, `organizacion/views.py`
(`DelegacionesMixin`).

## Archivos del equipo que se tocaron (para el merge)

`cuentas/permisos.py` (funciones nuevas al final), `cuentas/urls.py` (6 rutas nuevas), `organizacion/views.py` (mixin de delegaciones),
`templates/cuentas/mi_cuenta.html` (rehecha), `templates/organizacion/delegacion_list.html` (botones de estado con confirmación),
`templates/includes/nav_coordinador.html` y `nav_delegado.html`, `agenda/static/agenda/tema.css` (estilos de Mi cuenta) y las pruebas que
suponían que solo el Administrador administra delegaciones o que el Coordinador no tenía esos enlaces (`organizacion/test_integracion.py`,
`organizacion/test_navegacion.py`, `actividades/tests/test_navegacion.py`). El resto es archivo nuevo; las pruebas del CRUD del Administrador
(`cuentas/tests/test_crud_usuarios.py`) no se modificaron.
