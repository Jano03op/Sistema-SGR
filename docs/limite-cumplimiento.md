# Cumplimiento: tope de 120 % por ítem

Agenda, Metas y resúmenes comparten el resultado del cargo en su delegación.
Solo las evidencias actualmente aprobadas dentro del período aportan al avance.
El nuevo tope se aplica al calcular, sin borrar ni reescribir actividades o evidencias.

## Cálculo

1. Porcentaje del ítem = mínimo entre avance / meta × 100 y 120.
2. Aporte = ponderador × porcentaje / 100.
3. Resultado del cargo = suma de aportes, sin recortarla a 100 %.

Con meta 10 y ponderador 25 %:

| Avance aprobado | Porcentaje | Aporte |
| --- | --- | --- |
| 10 | 100 % | 25 % |
| 12 | 120 % | 30 % |
| 13 | 120 % | 30 % |

Los ponderadores siguen sumando 100 %. Sin meta o con meta cero el aporte es cero.
No cambian los umbrales del semáforo: verde desde 80, ámbar desde 60.

## Resultado individual sobre la base del cargo

La base del cargo no cambia: es el resultado compartido y ponderado descrito arriba, y cada funcionario del cargo ve el mismo número. Además, cada funcionario tiene su **resultado individual**, que parte de esa base y aplica solo sus propios registros: +10 puntos por felicitación asignada con respaldo formal y −30 por reclamo asignado, con límite [0, 120]. Un compañero sin registros conserva el resultado del cargo y nunca recibe el ajuste de otro.

Las pantallas muestran «Base del cargo (compartida)», «Ajuste individual» y «Resultado individual (límite 0–120)» en Mi cumplimiento, en el detalle de funcionario del Delegado y en el tablero del equipo. Las metas trimestrales son cantidades de referencia y no alteran ninguna de las dos fórmulas. El detalle de la regla y sus ejemplos está en [reglas de reconocimientos](reglas-reconocimientos.md); el registro de los datos está en [felicitaciones y reclamos](felicitaciones-reclamos.md).

## Lectura de las pantallas

Las etiquetas muestran el porcentaje real calculado, hasta 120 %. Las barras y
el anillo usan escala 0–120 %: 100 % ocupa cinco sextos y 120 % completa el
contenedor. Sus valores accesibles usan el mismo máximo de 120.
Los permisos y la privacidad de fotos y datos personales no cambian.

## Verificación

La suite corregida pasó 640 pruebas aisladas. Los casos públicos comparan 100%, 120% y avance superior al tope en Perfil, Metas y resumen, preservando actividades/evidencias. La prueba independiente de dos ítems verificó aportes 30 + 15 = 45%, sin cambiar ponderadores ni privacidad. Ego Lite comprobó etiquetas reales y máximo accesible 120, con barras contenidas, en la copia poblada; esa cuenta estaba por debajo del tope y los casos exactos 120% se probaron con datos aislados. Capturas no disponibles por ventana minimizada.

Ver también [resúmenes de delegaciones](resumen-delegaciones.md).
