# SGR: inventario histórico del sistema de partida

**Histórico, no describe el estado implementado.** Inventario de fuentes de `main` al crear `fix/templates` desde `9565ac0`. No es una propuesta ni una aprobación del oscuro actual. La guía objetivo es [design.md](../design.md).

## Fuentes y precedencia

1. `templates/base.html`: tokens de base, fuentes y componentes generales.
2. `agenda/static/agenda/tema.css`: valores explícitos por tema y sobreescrituras globales.
3. `agenda/static/agenda/agenda.css`: composición y componentes de agenda.

El inventario se sincronizó antes de definir la guía objetivo. No se modificaron esas fuentes. La declaración base crema/marfil no equivale al claro efectivo, que actualmente usa blanco.

## Colores existentes

Son 22 tokens por paleta (incluidos los dos alias finales), no todos los colores literales de la aplicación.

| Token | Base | Claro explícito | Oscuro explícito | Uso |
|---|---|---|---|---|
| `--bg` | `#F6F2EA` | `#FFFFFF` | `#121212` | Fondo |
| `--surface` | `#FFFDF9` | `#FFFFFF` | `#1C1C1F` | Superficies |
| `--ink` | `#1F2A33` | `#1F2A33` | `#ECECEE` | Texto |
| `--muted` | `#4A5560` | `#4A5560` | `#A3A3AB` | Texto secundario |
| `--line` | `#E2DACB` | `#E2DACB` | `#2E2E33` | Bordes |
| `--accent` | `#7A1B1E` | `#7A1B1E` | `#E58A90` | Acento |
| `--accent-fg` | `#FFFFFF` | `#FFFFFF` | `#FFFFFF` | Texto sobre acento |
| `--nav` | `#7A1B1E` | `#7A1B1E` | `#7A1B1E` | Marca |
| `--nav-2` | `#591314` | `#591314` | `#591314` | Marca profunda |
| `--soft` | `#F6E9E7` | `#F6E9E7` | `#2A1A1C` | Fondo suave |
| `--faro-a` | `#7A1B1E` | `#7A1B1E` | `#E58A90` | Ilustración |
| `--faro-b` | `#0E5C68` | `#0E5C68` | `#5DB4C0` | Información |
| `--faro-c` | `#1F2A33` | `#1F2A33` | `#ECECEE` | Ilustración |
| `--faro-l` | `#F6E9E7` | `#F6E9E7` | `#2A1A1C` | Ilustración |
| `--ok` | `#166534` | `#166534` | `#5FCB8A` | Éxito |
| `--warn` | `#92400E` | `#92400E` | `#E5B35A` | Advertencia |
| `--bad` | `#991B1B` | `#991B1B` | `#F0827A` | Error |
| `--ok-bg` | `#DCFCE7` | `#DCFCE7` | `#16301F` | Fondo éxito |
| `--warn-bg` | `#FEF3C7` | `#FEF3C7` | `#33290F` | Fondo advertencia |
| `--bad-bg` | `#FEE2E2` | `#FEE2E2` | `#3A1B19` | Fondo error |
| `--granate` | — | `#7A1B1E` | `#9B2226` | Alias landing |
| `--crema` | — | `#FFFFFF` | `#121212` | Alias landing |

Fuente de la columna Base: `templates/base.html`; columnas de temas: `agenda/static/agenda/tema.css`. En oscuro, este último también fija botones primarios a `#9B2226`, sin respetar las variantes `.ok` y `.bad`.

Otros alias de landing, todos en `tema.css`: `--granate-oscuro` (`#591314` en ambos), `--tinta` y `--tinta-suave` (iguales a ink y muted), `--azul-costero` (igual a faro-b), `--linea` (igual a line). `--trazo` oscuro vale `#2E2E33`.

## Tipografía existente

Fuente: `templates/base.html`. Tres familias:

- `--f-display`: Fraunces, Georgia, serif; títulos 32 / 23 / 17 px; interlineado 1.15.
- `--f-body`: Inter, system-ui, sans-serif; cuerpo 15 px / 1.5; botones y tablas 14 px; ayudas 13 px.
- `--f-mono`: JetBrains Mono, ui-monospace, monospace; tamaño .92em y números tabulares.

`agenda/static/agenda/agenda.css` fija el encabezado de página en 28 px. La aplicación carga fuentes de Google; el tablero de inventario usa solo sus fallbacks locales, sin recursos externos.

## Geometría existente

No hay tokens centralizados de geometría. Estos valores son literales observados, no una escala normalizada.

| Grupo | Valores observados | Fuente |
|---|---|---|
| Espaciado: 6 ejemplos | 4, 8, 12, 14, 16, 24 px | `templates/base.html` |
| Radios: 6 variantes | 4, 5, 6, 8, 12, 99 px | `templates/base.html`, `agenda/static/agenda/tema.css` |
| Sombra tarjeta oscura | `0 1px 2px rgba(0,0,0,.4)` | `agenda/static/agenda/tema.css` |
| Sombra notificación | `0 12px 32px rgba(0,0,0,.28)` | `agenda/static/agenda/tema.css` |
| Sombra modal | `0 20px 40px rgba(0,0,0,.3)` | `agenda/static/agenda/agenda.css` |
| Contenedor | max-width 1140 px; padding 20px 16px 56px | `templates/base.html` |

## Componentes existentes

| Grupo | Composición actual | Fuente |
|---|---|---|
| Navegación | `.nav`, `.brand`, `.me`, `.rolepill`, `.out` | `templates/base.html` |
| Botones | `.btn`, `.sec`, `.lt`, `.sm`, `.ok`, `.bad` | `templates/base.html` |
| Contenido | `.hero`, `.card`, `.kpi`, `.grid`, `.tw` | `templates/base.html` |
| Formularios | `.form`, labels y controles globales, `.emsg` | `templates/base.html` |
| Estados | `.st`, `.sem`, `.banner`, `.bar` | `templates/base.html` |
| Paginación y avisos | `.pager`, `.swal`, autocierre visual a 5 s | `agenda/static/agenda/tema.css` |
| Agenda | `.pg-head`, `.pill`, `.persona`, `.meter`, `.cum`, `.modal`, `.lienzo` | `agenda/static/agenda/agenda.css` |

## Límites de este inventario

- Incluye tokens principales y ejemplos de componentes, no certificación de contraste ni captura del renderizado.
- `agenda.css` contiene reglas duplicadas y colores literales adicionales en tarjetas y estados.
- `base.html` también declara una paleta bajo preferencia del sistema sin `data-theme`; el script inicial normalmente fija un tema explícito.
- El tablero `system.html` ahora muestra las dos paletas aprobadas; es una muestra estática, no una implementación funcional. Las fuentes y valores de este inventario siguen siendo históricos.
