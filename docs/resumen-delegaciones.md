# Resúmenes preliminares de delegaciones

Coordinador y Administrador consultan `/agenda/delegaciones/` y
`/agenda/delegaciones/<pk>/`. Son páginas de lectura (GET); Funcionario y
Delegado no tienen acceso. No hay nuevos perfiles ni acceso a archivos.

## Qué significan las cifras

Las tarjetas muestran nombre, estado de la delegación, funcionarios activos,
cumplimiento y actividades del período seleccionado. El detalle conserva las
tarjetas por cargo y agrega nombre, cargo y conteos personales del equipo activo.
No se muestran contactos, correos, teléfonos, descripciones, fotos ni enlaces a
evidencias o al perfil reservado al Delegado. La lista global y El Tubo no
exponen nombres de funcionarios.

Los conteos incluyen todas las actividades del personal actualmente activo de
la delegación, no solo las marcadas para agenda, dentro de las fechas inclusivas
del período. Total = aprobadas + en revisión + rechazadas + sin evidencia.
Son estados actuales de la evidencia, no un historial de decisiones. No se
calculan vencimientos. Los inactivos se excluyen de estos conteos y de la tabla.

**Cumplimiento del cargo** es el resultado canónico compartido: no una nota
individual. Dos personas del mismo cargo pueden tener conteos distintos y el
mismo porcentaje. La delegación conserva el promedio canónico de los resultados
de sus funcionarios activos; no divide aprobaciones personales por metas.
Las aprobaciones históricas de personal inactivo siguen aportando al avance
canónico del cargo. Cada ítem tiene un tope de 120 % antes de ponderar;
los totales no se recortan a 100 %. Las barras usan escala 0–120 % y las
etiquetas conservan el porcentaje calculado. Ver [regla y ejemplos](limite-cumplimiento.md).
El resumen del inicio del coordinador conserva su alcance.

Sin período abierto se pide seleccionar uno del historial y no se cuenta todo
el historial. Se indica cuando no hay personal activo o actividades en el período.

## Orden y navegación

Una sola barra GET reúne Período, Ordenar por y Dirección; **Aplicar** envía
los tres controles y mantiene sus selecciones visibles. Usa `periodo`, `orden`
y `direccion=asc|desc` (Ascendente/Descendente).
El valor predeterminado es `nombre`, ascendente; los empates usan PK ascendente
en ambas direcciones. Los nombres y cargos se comparan sin distinguir mayúsculas.

- Delegaciones: `nombre`, `cumplimiento`, `funcionarios`, `total`, `pendientes`.
- Funcionarios: `nombre`, `cargo`, `cumplimiento_cargo`, `total`, `aprobadas`,
  `pendientes`, `rechazadas`, `sin_evidencia`.

`pendientes` se presenta como **En revisión**. `total` ordena actividades,
no porcentaje. Valores fuera de estas listas producen HTTP 400 mediante
BadRequest (`Orden inválido.`), sin cambios de datos. No se acepta SQL arbitrario.
El período se conserva al ordenar, entrar en una delegación y volver a la lista;
la misma barra conserva el orden al cambiar de período. Volver a la lista
restablece su orden predeterminado (los campos de ambas páginas son distintos).

## Lectura y accesibilidad

Las tarjetas separan los cuatro estados en pares etiqueta/valor y enlazan completas
a su detalle. El resumen horizontal y los cargos conservan el porcentaje canónico.
La tabla global no se reagrupa por cargo: mantiene el orden solicitado entre todos
los funcionarios, con ocho columnas y cifras alineadas a la derecha. En móvil,
su región «Conteos por funcionario» recibe foco para desplazarse con teclado.

**Cómo se calcula** abre una explicación nativa, utilizable sin JavaScript, sobre
conteos y cumplimiento compartido. El alcance de personal activo, el período,
los avisos de cierre y los estados vacíos permanecen visibles fuera del desplegable.
Los estilos específicos usan los tokens existentes de ambos temas; no agregan
fuentes ni dependencias y desactivan las transiciones con movimiento reducido.
La nueva composición aún requiere comprobación visual en navegador.
