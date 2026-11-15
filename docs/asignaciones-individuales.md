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
