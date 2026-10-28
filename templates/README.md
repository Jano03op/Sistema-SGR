# Dónde modificar templates y estilos

Conservar las pantallas en su módulo y reutilizar la base común. Esta organización no cambia rutas, permisos ni funcionalidades.

## Templates

| Ubicación | Responsabilidad |
|---|---|
| `base.html` | Estructura general, carga de recursos, navegación por rol y mensajes. |
| `includes/` | Navegación y componentes compartidos entre módulos. |
| `cuentas/` | Acceso, usuarios y páginas de inicio de cada rol. |
| `agenda/` | Perfil, tableros, resumen de delegaciones y El Tubo. |
| `agenda/partials/` | Componentes de Agenda reutilizados por otras pantallas cuando corresponde. |
| `actividades/` | Registro, asignación, evidencia, validación e historial. |
| `organizacion/` | Delegaciones y cargos. |
| `indicadores/` | Pautas, metas, ítems y períodos. |

El inicio por rol de `cuentas/` y el tablero de `agenda/` son pantallas distintas. Antes de mover o retirar un template, comprobar sus referencias en vistas, herencia, includes y pruebas; nombres parecidos no demuestran duplicación.

## Estilos y scripts

Los recursos compartidos permanecen en `agenda/static/agenda/`, sin cambiar la configuración de archivos estáticos.

1. `base.css`: reglas generales extraídas de `base.html` (variables predeterminadas, tipografía, navegación, formularios, tablas y componentes).
2. `tema.css`: variables y ajustes de los temas claro y oscuro; se carga después de `base.css`.
3. `agenda.css`: primitivas compartidas cargadas desde `agenda/base_agenda.html`, `actividades/cambios.html` y `actividades/historial_actividad.html`. No es exclusivo de Agenda. Mantener una definición canónica por componente y conservar sus reglas adaptables; los ajustes de período y perfil permanecen al principio. La sección `.linea-tiempo` pertenece únicamente al historial de una actividad.

`tema.js` maneja el selector de tema. El script inicial del `<head>` permanece en `base.html` para establecer la preferencia antes de cargar las hojas de estilo. Las páginas pueden añadir recursos mediante `extra_head` y `extra_scripts`.

Al cambiar estilos compartidos, conservar el orden de carga y comprobar los módulos consumidores. Evitar copiar reglas globales dentro de cada template; los estilos particulares de una pantalla deben mantener un alcance específico.

## Verificación

Con el entorno del proyecto configurado y `DJANGO_DB_NAME=':memory:'`, ejecutar `python manage.py test agenda.test_tema` desde la raíz del proyecto. Estas pruebas comprueban variables de tema, orden de las hojas de estilo, disponibilidad del CSS global y selector de tema. No sustituyen una revisión visual en navegador.
