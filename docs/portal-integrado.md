# Portal canónico: consulta por rol

El portal adapta el diseño validado de `3b95112` (perfil, tarjetas, medidor,
barras y tabla del Tubo) sin importar sus modelos. **Actividad, Evidencia y
Validacion de Actividades son la única fuente de actividad y aprobación.**
No está validado para producción; la comprobación visual real corresponde a T4.

## Acceso rápido

1. Entrar por `/cuentas/inicio/`: conserva las operaciones anteriores y agrega
   enlaces al portal. `/portal/` dirige al inicio correspondiente al rol.
2. Elegir el período abierto o uno histórico desde el selector de cada pantalla.
3. Usar los enlaces canónicos para registrar, entregar evidencia, asignar,
   validar, revisar historial, configurar pautas o gestionar períodos.

| Rol | Pantallas de consulta | Límite |
|---|---|---|
| Funcionario | Mi perfil y El Tubo | Actividades propias; Tubo solo las marcadas `ingresa_agenda` |
| Delegado | Tablero, detalle de Funcionario y El Tubo | Solo su delegación; detalle exige rol Funcionario |
| Coordinador | Delegaciones, detalle por cargo y El Tubo | Solo agregados; sin filas individuales, contactos ni fotos |
| Administrador | Resúmenes globales, Tubo agregado y panel de enlaces | Mismo límite de consulta; usuarios/Organización/períodos conservan autorización propia |

El detalle del Delegado enlaza asignación, validación actual, historial y pautas.
Esos destinos mantienen sus selectores y permisos existentes; no se convierten
en operaciones distintas ni reciben autoridad desde el portal.

## Cálculo y períodos

- El avance cuenta únicamente actividades con **evidencia actualmente aprobada**,
  cuya fecha está entre inicio y fin del período, inclusive. Historial de una
  aprobación anterior no sustituye el estado actual. No hay estados ficticios
  persistidos en Actividad ni sincronización con tablas auxiliares.
- Meta individual = objetivo de la pauta / Funcionarios activos del cargo y
  delegación. Porcentaje del ítem = mínimo de 100 y avance / meta × 100;
  meta cero produce cero. Ponderado = porcentaje × peso / 100.
- El total individual suma ponderados. Cargo y delegación promedian los totales
  individuales, **después** de aplicar cada tope, no el avance agregado antes
  del tope. Los grupos vacíos dan cero. Se usa Decimal, sin flotantes.
- Ejemplo del origen: 214/270 muestra 79%; con peso 25 aporta 19,81.
  Semáforo fijo: verde desde 80, ámbar desde 60, rojo debajo; compara el entero
  redondeado a mitad hacia arriba, igual que el porcentaje mostrado.
- Sin período abierto ni selección histórica se muestra aviso y avance vacío,
  nunca todo el historial. Identificadores malformados dan 400 y períodos
  inexistentes 404. Un período invertido o solapado se rechaza con 400 incluso
  si fue insertado omitiendo validación de negocio.
- Las lecturas preservan ítems y catálogos inactivos ligados a pautas históricas.
  No ofrecen destinos nuevos de escritura: los formularios T1/T2 siguen
  excluyendo catálogos inactivos. Editar una meta actual no reasocia ítems ni
  modifica la meta de un período cerrado.

## Fronteras de implementación

| Archivo | Responsabilidad |
|---|---|
| `portal/cumplimiento.py` | Aritmética pura y filas de resultado; sin ORM |
| `portal/selectores.py` | Alcance, período y lecturas en lote; agregados globales sin identidades en sus salidas |
| `portal/views.py` | Roles, GET y composición de respuesta |
| `portal/presentacion.py`, plantillas y filtros | Contexto de período y formato visual; sin escrituras |

Se reutiliza `actividades.permisos.exigir_roles`, incluida la limpieza de
sesiones revocadas. Las consultas de avance en lote reproducen el contrato
`Actividad.aprobadas_de`: mismo funcionario/ítem, estado aprobado y límites de
fecha. Así no se consulta por cada persona y cada ítem. No se agregan
repositorios genéricos, modelos, migraciones ni servicios de escritura.

En El Tubo, primero se restringe rol, período y marca de agenda; **ese mismo
queryset** origina opciones de ítem, estado y Funcionario. Los filtros solo
reducen ese alcance. Los roles globales no reciben selector de Funcionario y
su envío manual se rechaza. No se incrustan filas individuales ocultas,
atributos de datos, JSON ni enlaces de imágenes en los resúmenes globales.

Las fotos siguen exclusivamente en `actividades:archivo_evidencia`: dueño o
Delegado de su delegación. Marcar agenda no las vuelve públicas. Coordinador y
Administrador siguen recibiendo 403 en ese endpoint; no existe un nuevo
endpoint de imágenes en Portal. Todas las rutas del portal son GET; POST no
muta y devuelve 405 al rol permitido o 403 al no autorizado.

## Controles del origen deliberadamente ausentes

No se importan campana/lectura de avisos, confirmación de compromisos,
parámetros de umbral, sembrador demo ni controles de edición, desactivación,
retiro del Tubo o validación que dependían de `portal.Actividad`. No existe una
operación canónica autorizada equivalente para esos controles. El Tubo es una
consulta de la marca existente; no incorpora un nuevo interruptor de escritura.
No se carga el JavaScript del origen que invocaba esas operaciones.

Se conservan nombres familiares de vistas (`perfil`, `dashboard`,
`funcionario_detalle`, `delegaciones`, `delegacion_detalle`, `panel_admin`,
`tubo`) y las rutas previas de Actividades, Indicadores y Cuentas.
Los marcadores de otras funciones pendientes siguen siendo marcadores.

## Verificación reproducible

Con `PYTHONDONTWRITEBYTECODE=1`, `DJANGO_DB_NAME=:memory:` y `DJANGO_DEBUG=1`:

```text
.venv/Scripts/python.exe manage.py test portal --verbosity 1
.venv/Scripts/python.exe manage.py test portal actividades indicadores organizacion cuentas --verbosity 1
.venv/Scripts/python.exe manage.py makemigrations --dry-run --check
.venv/Scripts/python.exe manage.py check
```

`portal/tests.py` comprueba ejemplos aritméticos, límites de fechas, decisiones
canónicas, agregados consistentes, catálogo histórico, navegación, roles,
revocación, ausencia de datos centinela en HTML/opciones, rutas deliberadamente
ausentes y fotos protegidas. Compara también el número de consultas al crecer
el equipo. Son pruebas HTTP/SQLite y estructura HTML, no navegador ni MySQL.

### Evidencia observada de T3

- Prueba focal: 19 pruebas aprobadas; integración de los cinco módulos: 409
  aprobadas, ambas con salida 0 y SQLite efímero creado y destruido.
- `makemigrations --dry-run --check`: sin cambios; `check`: sin incidencias;
  ambos con salida 0. Portal no agrega modelos ni migraciones.
- Diferencial efímero contra `38f9d03`: 119 sondas idénticas tras normalizar
  únicamente navegación/aviso autorizados y CSRF volátil; conserva respuestas
  de permisos, datos, decisión aprobada e historial. Ambos procesos terminan
  con salida 0 y stdout/stderr coincidentes. No se incorpora la sonda al código
  de pruebas ni se abre una base de equipo o preview.
- La primera integración falló en cuatro subcasos que buscaban el texto antiguo
  del aviso; se aclaró también qué funciones siguen sin implementar. Una
  ampliación de instantáneas tuvo un error de prueba `pk`/`id`, corregido antes
  del resultado final. El primer diferencial requería normalizar los cambios
  de navegación también en respuestas 403; no se normalizaron sus permisos.
