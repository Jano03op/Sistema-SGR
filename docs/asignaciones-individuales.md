# Metas individuales por funcionario

Cada asignación identifica funcionario, ítem y período y guarda su propia cantidad exigida y ponderación.
Se reutilizan las fechas exactas de `Periodo`: no se crea un calendario trimestral paralelo.

## Modelo y esquema

`AsignacionMetaFuncionario` conserva cantidad entera positiva, peso entre 1 y 100 y unicidad por funcionario/ítem/período.
El presupuesto máximo de 100 % considera los ítems compatibles con el cargo y delegación vigentes del funcionario.
Un traslado no borra las filas anteriores ni permite arrastrarlas al alcance nuevo.
`MetaItem` queda intacto como plantilla compartida; esta unidad agrega la tabla con la migración `0002`.

## Alcance de esta unidad

Esta unidad incorpora persistencia y validación del modelo, no habilita todavía la pantalla de gestión ni reemplaza el cálculo.
La copia inicial del período abierto, las operaciones acotadas y su interfaz se incorporan en las siguientes unidades del seguimiento.
No se autoriza migrar la base activa, publicar ni desplegar.

## Comprobación aislada

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 DJANGO_MAIL_MODE=console python manage.py test indicadores.tests.test_modelo_asignaciones_funcionario
```

## Copia inicial del período abierto

`0003` es una migración solo de datos y atómica, separada del esquema `0002`.
Copia cantidad y ponderación exactas de cada plantilla del período abierto a cada funcionario activo del mismo cargo y delegación, sin repartirlas.
No modifica las plantillas ni registros anteriores y no crea asignaciones retroactivas en períodos cerrados.
Las filas derivadas no inventan un autor humano; una nueva ejecución no duplica su clave.
Antes de escribir valida cantidades, ponderaciones y presupuesto máximo de 100 % del grupo de origen.
Si el origen es inválido, la copia falla sin normalizarlo ni dejar filas a medias: queda el esquema vacío de `0002`, con `0003` pendiente.
La operación explícita de gestión y el cálculo personal se incorporan en las próximas unidades.

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 DJANGO_MAIL_MODE=console python manage.py test indicadores.tests.test_migracion_asignaciones_funcionario
```

## Guardado individual transaccional

`guardar_asignaciones(actor, funcionario, periodo, valores, delegacion=None)` recibe `{item_id: (peso, cantidad)}`.
El Delegado escribe dentro de su delegación; el Administrador conserva la selección de delegación activa.
La identidad y el funcionario se releen bajo bloqueo; se rechazan permisos revocados, ítems ajenos, valores inválidos y períodos cerrados sin escrituras parciales.
Los pesos editables más los pesos fijos de ítems inactivos suman exactamente 100 %.
La redistribución valida el conjunto completo y conserva los identificadores existentes.
Un traslado conserva los datos anteriores, pero solo la asignación compatible vigente consume el presupuesto.
Los selectores básicos `asignaciones_de` y `mapa_asignaciones` sirven a código de confianza; la lectura autenticada se agrega en la próxima unidad.

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 DJANGO_MAIL_MODE=console python manage.py test indicadores.tests.test_asignaciones_funcionario
```

## Lectura autenticada

`leer_asignaciones(actor, funcionario, periodo, delegacion=None)` devuelve un QuerySet autorizado.
El Funcionario lee solo lo propio; el Delegado lee su delegación activa; el Administrador puede elegir delegación o conservar la lectura global permitida.
La autorización queda en la consulta real, además de los rechazos previos: un traslado antes de evaluarla no expone los ítems del destino a la delegación anterior.
La lectura propia y la del Administrador global siguen el alcance compatible vigente, sin arrastrar filas históricas de otro cargo/delegación.

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 DJANGO_DB_NAME=:memory: DJANGO_DEBUG=1 DJANGO_MAIL_MODE=console python manage.py test indicadores.tests.test_lectura_asignaciones_funcionario
```
