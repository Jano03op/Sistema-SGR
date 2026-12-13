# Ítems y Metas: tablero de cargos con drawers
Reemplazar las pestañas de `/indicadores/metas/` (rol Delegado) por un tablero de cards por cargo con dos drawers de edición, sin cambiar endpoints, acciones POST, validaciones ni reglas de negocio.

## Specs
- S1: «Encabezado (1 fila)»: delegación, título `Ítems y Metas`, selector `Período` inline con recarga automática, rango de fechas; a la derecha buscador en vivo `Buscar cargo o funcionario...` que filtre cards y filas. «Franja resumen superior» con cumplimiento ponderado global, cargos activos y funcionarios con meta.
- S2: «Grilla de Cards por Cargo (2 columnas en escritorio)». Cabecera: cargo + cantidad de funcionarios, resumen `N ítems · 100% ponderado` (rojo si ≠ 100%), botón `Editar plantilla`, bloque `Cumplimiento ponderado del cargo` con semáforo (`< 50%` rojo, `50–79%` ámbar, `≥ 80%` esmeralda) y barra. Cuerpo: filas clickeables con avatar de iniciales, nombre, badge `Personalizada`, alerta si la ponderación ≠ 100%, barra de avance, cantidad de metas, porcentaje base y `Final X%` cuando hay ajuste, e indicador `Editar →` al pasar el cursor.
- S3: «Drawer 1: Editar plantilla del cargo», panel desde la derecha cerrable con `X`, clic fuera o `Esc`. Barra superior fija con «Ponderación total en vivo» (verde en 100%, rojo indicando lo que falta o sobra) y `+ Añadir ítem`. Filas editables: nombre, `Objetivo base`, `Ponderación` con `%` integrado en el input y eliminar como «ícono fantasma» (neutro, rojo solo en hover). Pie fijo con `Cancelar` y `Guardar plantilla` deshabilitado mientras la suma no sea 100%.
- S4: «Drawer 2: Editar metas del funcionario». Navegación `‹ Anterior` / `Siguiente ›` con contador `1 de N en <Cargo>`. Encabezado con avatar, nombre, badge del cargo, enlaces `Ver ficha`, `Ausencias`, `Felicitaciones`, y `Cumplimiento total` en vivo (`Base X% · ±Y pts`). Sección «Metas individuales» sin el botón `Añadir ítem en la plantilla`, con badge de ponderación en vivo y `Restablecer plantilla`; por ítem: nombre, `Base plantilla: X · Y%`, barra `done / goal`, inputs de `Objetivo` y `Ponderación (%)`. Sección «Objetivos de felicitaciones y reclamos»: dos tarjetas compactas con mínimo/máximo y conteos registrados, estado en vivo y badge de ajuste neto. Pie fijo con un único `Guardar cambios` primario a la derecha, deshabilitado si la ponderación ≠ 100%.
- S5: «Mantén soporte completo para modo oscuro y modo claro con los tokens de SGR y unifica todo el micro-copy a trato formal (usted).»
- S6 (contrato de no regresión): «sin alterar las reglas de negocio ni romper los endpoints actuales.» Se conservan acciones POST, nombres de campos, validaciones, mensajes, redirecciones y permisos existentes.

## Contrato de datos (nuevo, aditivo)
Añadir al contexto de `metas` una clave `tablero` construida en un módulo nuevo `indicadores/tablero_metas.py`, reutilizando `filas_propias`, `total_filas`, `redondear`, `nivel`, `promedio` y `ajuste_de_conteos`; sin nuevas reglas. Estructura:
- `tablero = {'cumplimiento': int, 'cargos_activos': int, 'funcionarios_con_meta': int, 'cargos': [ ... ]}`
- cada cargo: `{'cargo': Cargo, 'funcionarios_total': int, 'items': int, 'ponderacion': int, 'cumplimiento': int, 'nivel': str, 'filas': [ {'persona', 'iniciales', 'metas': int, 'base': int, 'final': int, 'delta': int, 'personalizada': bool, 'ponderacion': int, 'avance_pct': int} ]}`
- `personalizada`: comparación de `AsignacionMetaFuncionario.objetivo/peso` contra `MetaItem.objetivo/peso` de los ítems activos del cargo (misma comparación que `views.py:376`).
- `cumplimiento` del cargo: promedio de `final` de sus funcionarios con meta; global: promedio de los cargos con meta. `funcionarios_con_meta` cuenta personas con al menos una asignación vigente.
Ninguna clave existente del contexto se elimina ni se renombra. `vista`, `filas`, `filas_ind`, `referencias`, `cumplimiento`, `resultados`, `total_pct` y el resto siguen disponibles con su semántica actual.

## Tasks
- T1 [S1, S2, S6] Hecho — `indicadores/tablero_metas.py` construye el tablero por cargo con agregados; `views.metas` gana solo la clave `tablero`. commit: pendiente.
- T2 [S1, S2] Hecho — encabezado de una fila con período automático y rango, buscador en vivo, franja resumen y grilla de cards 2→1. commit: pendiente.
- T3 [S3] Hecho — drawer de plantilla con ponderación en vivo, `%` dentro del input, eliminar fantasma y guardado por el endpoint existente. commit: pendiente.
- T4 [S4] Hecho — drawer de funcionario con `‹ Anterior`/`Siguiente ›`, metas, reconocimientos, enlaces `Ver ficha`/`Ausencias`/`Felicitaciones` y un único `Guardar cambios` encadenado. commit: pendiente.
- T5 [S5] Hecho — tokens claro/oscuro, copy formal y pruebas actualizadas; semáforo propio del tablero (<50 rojo, 50–79 ámbar, ≥80 esmeralda). commit: pendiente.

Ajustes de cierre (segunda ronda): metas individuales como tarjetas `div` con hover neutro, inputs `Objetivo`/`Ponderación` en una fila con `%` dentro del campo, enlaces del funcionario en línea bajo el nombre, `Restablecer plantilla` junto a la ponderación en vivo, y ajuste de reconocimientos en `pts` sin dos puntos en los labels.

Ajustes de cierre: `Ver ficha`/`Ausencias`/`Felicitaciones`, dos tarjetas de reconocimientos con estado en vivo, recálculo de Base al editar `Objetivo`, `Aplicar` solo dentro de `<noscript>` y semáforo con los cortes pedidos.

Evidencia: 150-160 pruebas de `indicadores.tests`, contexto de asignaciones y sistema visual en verde. Navegador a 1440×1000 en claro y oscuro: tres cards con ponderación y cumplimiento, badge `Personalizada` y alerta `Ponderación 90%`, buscador filtrando a `AP ADM.`/Valentina, drawer de plantilla con 3 filas y guardado que persiste `objetivo` y mantiene mensaje/redirección, drawer de funcionario `1 de 3 en Terreno` con enlaces renombrados y un solo botón primario deshabilitado al 90 %, y guardado encadenado que actualizó metas individuales (objetivo 13) y reconocimientos (mínimo 2) en una acción.

## Log
- L1: «Refactoriza la vista **Ítems y Metas** (`/indicadores/metas/`) del rol Delegado reemplazando las pestañas (`Metas por funcionario` / `Plantilla del cargo`) y la navegación con pérdida de contexto por un **tablero visual de Cards por Cargo** con **drawers laterales de edición**, sin alterar las reglas de negocio ni romper los endpoints actuales.» (detalle en S1-S6)
