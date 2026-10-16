# Alcance propuesto para EVA 2

El equipo propone seis entidades para desarrollar CRUD y pruebas de reglas. **La propuesta está pendiente de validación del profesor**; la estructura actual no demuestra esa implementación.

## Entrega propuesta

| Entidad | Tipo | Aplicación prevista |
|---|---|---|
| Delegacion | Maestro organizacional | `organizacion` |
| Cargo | Maestro de puestos de trabajo | `organizacion` |
| Usuario | Identidad aprobada y acceso básico; CRUD pendiente | `cuentas` |
| Item | Maestro de indicadores por cargo | `indicadores` |
| Periodo | Maestro temporal | `indicadores` |
| Meta | Configuración de ítem por periodo | `indicadores` |

Meta no es un catálogo independiente: configura objetivo y peso para un ítem en un periodo. Los cuatro roles de identidad son fijos y aprobados; Cargo describe un puesto, no un permiso.

## Estado real de esta base

- Django utiliza `cuentas.Usuario`, con correo, rol explícito y relaciones validadas; Cargo y Delegacion son catálogos mínimos implementados.
- Están conectadas `/`, `/login/`, `/cuentas/inicio/` y `/cuentas/salir/`. El acceso básico usa CSRF, inicio autenticado por rol persistido y salida POST. Las otras aplicaciones no tienen rutas operativas.
- La desactivación revoca sesiones en la siguiente resolución; reactivar no revive cookies anteriores. No se cancelan peticiones en curso.
- Los tableros son maquetas identificadas como tales, sin datos ni acciones de negocio implementados. No existe CRUD ni autorización por operación.
- Las pruebas separan reglas puras, ORM/SQLite e integración HTTP de autenticación. No prueban un navegador ni concurrencia multiproceso.
- Expiración, límites de intentos y recordar sesión no están adoptados. La base no está preparada para producción y la revisión nativa sigue pendiente.

## Fuera de esta evaluación propuesta

Actividades, evidencias, compromisos, transacciones de negocio, flujos de estados y tableros calculados quedan para la evaluación siguiente. Sus carpetas o pantallas no significan funcionalidad disponible.

La auditoría del administrador de Django es propia del administrador, no un CRUD manual ni una auditoría de negocio completa. La auditoría de negocio queda planificada, no implementada.

## Acuerdos necesarios

Validar con el profesor las seis entidades, bajas de usuarios y pruebas exigidas. El contrato de identidad y sus asignaciones ya está aprobado; queda acordar la matriz de permisos antes de implementar operaciones. Consultar [datos](diccionario-datos.md), [permisos](roles-permisos.md) y [pruebas](../../../plan-pruebas.md).
