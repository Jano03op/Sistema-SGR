# Organizaciones comunitarias

El catálogo común conserva organizaciones y su delegación responsable. En la navegación, abra **Organizaciones comunitarias** para consultar o administrar el catálogo según su rol.

## Uso

1. Busque por nombre, Nº REG. P.J. o REG. DIR. Nº, y filtre por estado, categoría y delegación responsable; use **Limpiar** para volver al listado completo. El listado muestra 50 organizaciones por página con navegación numerada que conserva los filtros. En pantallas pequeñas, cada organización aparece con sus datos apilados; use **Ver ficha** para abrir `comunitarias/<pk>/`, donde están todos los campos y las acciones editar, activar y desactivar.
2. Cree una organización: Administrador o Coordinador elige una delegación activa; Delegado y Funcionario quedan vinculados a su propia delegación.
3. Complete la ficha opcional y edite los datos permitidos. Solo Administrador y Coordinador pueden cambiar la delegación responsable. Use **Desactivar** o **Activar** y confirme para cambiar el estado; el registro se conserva.

| Rol | Alcance |
| --- | --- |
| Administrador | Consulta y administra todo el catálogo. |
| Coordinador | Consulta y administra todo el catálogo. |
| Delegado y Funcionario | Consultan todo; administran solo los registros de su delegación activa. |
| Otros roles | Sin acceso. |

## Ficha opcional

La ficha tiene URL propia (`organizacion/comunitarias/<pk>/`) y concentra todos los campos con las acciones editar, activar y desactivar; el listado ya no despliega el detalle dentro de la tabla.

La categoría puede dejarse **Sin clasificar**. También son opcionales domicilio legal, socios activos (entero no negativo) con un detalle de texto libre (por ejemplo `6 CLUBES`), fechas de constitución e inscripción y los identificadores de texto Nº REG. P.J. y REG. DIR. Nº. La delegación responsable representa el territorio. Los registros anteriores permanecen sin clasificar y con la ficha vacía; no se infiere una figura legal.

## Identidad y estado

El nombre es único globalmente, incluso entre delegaciones y registros inactivos. Se ignoran mayúsculas y espacios sobrantes para comparar; los acentos se conservan. Un nombre duplicado debe corregirse o recuperarse mediante la reactivación del registro existente. No hay borrado; la importación técnica desde un CSV local y la carga masiva desde la planilla municipal se describen más abajo.

La desactivación conserva los datos. La selección de organizaciones activas en gestiones futuras queda fuera de este mantenedor: aún no está vinculada a actividades ni solicitudes.

## Importación técnica desde CSV local

`python manage.py importar_organizaciones --csv ruta/local.csv --reporte ruta/rechazos.csv --dry-run`

El CSV UTF-8 requiere estas columnas, en orden: `nombre,domicilio_legal,territorio,socios_activos,fecha_constitucion,numero_registro_pj,fecha_inscripcion,registro_directorio`. Nombre y territorio resoluble a una delegación existente son obligatorios; los demás datos pueden quedar vacíos, pero se rechazan los valores presentes inválidos. No se crean delegaciones. Las fechas admiten texto ISO extendido `AAAA-MM-DD` o serial Excel válido (los seriales 1 a 59 corrigen el 29/02/1900 inexistente y el 60 se rechaza); los marcadores `S/Inf.` y `SIN INF.` dejan la fecha vacía y cualquier otro texto rechaza la fila. Los nombres duplicados se reportan sin duplicar registros.

`--dry-run` valida y escribe el reporte sin crear organizaciones. Omitirlo realiza la importación. `--csv` usa por defecto `data/organizaciones-comunitarias.csv` y `--reporte`, `data/rechazos-organizaciones.csv`; el reporte contiene fila, organización, columna y motivo. `--reporte` no puede apuntar al mismo archivo que `--csv`: se rechaza con un error antes de leer filas o escribir bytes, también con `--dry-run`, comparando la ruta resuelta, los alias con `..` y los enlaces simbólicos o duros.

Los valores opcionales inválidos no interrumpen la importación: por ejemplo un domicilio de más de 255 caracteres o un conteo de socios fuera del rango entero admitido se reportan en su columna real (`socios_activos` para el detalle derivado) y las filas válidas continúan. El reporte se escribe primero en un archivo temporal de la carpeta destino y se publica con un reemplazo atómico; si el destino no se puede escribir, la importación completa se revierte y el reporte anterior se conserva. Archivo y base no forman una transacción única entre sistemas distintos: si el reemplazo del reporte tiene éxito y la confirmación de la base falla después, el reporte nuevo permanece y la base se revierte. Elegir una ruta de reporte privada que no deba conservarse: el archivo se vuelve a escribir. Coordinar respaldo y autorización antes de importar en una base compartida. No subir CSV municipales ni reportes con datos personales al repositorio. Este corte no incluye datos municipales ni el generador desde Excel.

## Mantenimiento técnico

La clave única persistida es el SHA-256 del nombre normalizado con espacios colapsados y `casefold`; la restricción de base de datos protege inserciones simultáneas. Las mutaciones comprueban de nuevo la cuenta persistida bajo `_identidad_serializada` y bloquean las filas pertinentes. La migración `organizacion.0004_perfil_organizacion_comunitaria` agrega campos opcionales sin clasificar los registros existentes; verifíquela primero en una base aislada. No aplicar en una base compartida sin el proceso de despliegue correspondiente. La migración `organizacion.0007_socios_detalle_comunitaria` agrega `socios_detalle` y también requiere el mismo cuidado.

## Importación desde la planilla municipal

Los datos municipales no se versionan en Git. El CSV de origen se genera en local desde el libro municipal con un script que usa solo la biblioteca estándar (sin dependencias nuevas):

```
python scripts/generar_csv_organizaciones.py --xlsx "<ruta del libro municipal>"
```

Escribe `data/organizaciones-comunitarias.csv` con las columnas `nombre`, `domicilio_legal`, `territorio`, `socios_activos`, `fecha_constitucion`, `numero_registro_pj`, `fecha_inscripcion` y `registro_directorio`, e imprime su `sha256`. El archivo usado en la verificación de esta entrega tiene `sha256:10f9635e607680a2d6ffd7e2804a1b9b761e0fad2efdf1dec1f0124ae93ca03c`; compará ese valor con el que imprime el script. El comando de importación no necesita dependencias nuevas y es idempotente:

```
python manage.py importar_organizaciones --csv data/organizaciones-comunitarias.csv --dry-run
```

| Opción | Efecto |
| --- | --- |
| `--csv` | CSV de origen (por defecto `data/organizaciones-comunitarias.csv`). |
| `--reporte` | CSV de rechazos (por defecto `data/rechazos-organizaciones.csv`). |
| `--dry-run` | Valida y escribe el reporte, sin crear registros. |

Cada ejecución escribe el reporte con las columnas `fila`, `organizacion`, `columna` y `motivo`, de modo que ninguna fila se pierde en silencio. Volver a ejecutar no duplica: los registros que ya existen se reportan como `ya existe`.

| Territorio de la planilla | Delegación |
| --- | --- |
| `CIAS` | Las Compañías |
| `CENTRO` | Centro |
| `PAMPA` | La Pampa |
| `RURAL` | Rural |
| `ANTENA` | La Antena |
| `AV DEL MAR` | Avenida del Mar |
| `ALFALFARES` | Rechazado: no existe la delegación. |
| *(vacío)* | Rechazado: territorio vacío. |

Solo `nombre` y `territorio` son obligatorios; el resto de campos vacíos se guardan en blanco como en el mantenedor. Un valor presente pero inválido sí rechaza la fila: socios sin número, fecha no convertible o fecha fuera del rango 1900-01-01 a hoy. Los marcadores conocidos de la planilla (`S/Inf.` y `SIN INF.`, con o sin punto) se consideran ausencia de dato y quedan en blanco; cualquier otro texto en una columna de fecha rechaza la fila. Las fechas llegan como serial Excel y se convierten a fecha real. SOCIOS ACTIVOS conserva el número y el texto original en `socios_detalle` (por ejemplo `6 CLUBES`).
