# Alcance propuesto para EVA 2

El equipo propone seis entidades para desarrollar CRUD y pruebas de reglas. **La propuesta está pendiente de validación del profesor**; la estructura actual no demuestra esa implementación.

## Entrega propuesta

| Entidad | Tipo | Aplicación prevista |
|---|---|---|
| Delegacion | Maestro organizacional | `organizacion` |
| Cargo | Maestro de puestos de trabajo | `organizacion` |
| Usuario | Identidad, contrato por decidir | `cuentas` |
| Item | Maestro de indicadores por cargo | `indicadores` |
| Periodo | Maestro temporal | `indicadores` |
| Meta | Configuración de ítem por periodo | `indicadores` |

Meta no es un catálogo independiente: configura objetivo y peso para un ítem en un periodo. Los roles del sistema son fijos propuestos; Cargo describe un puesto, no un permiso.

## Estado real de esta base

- Django utiliza su identidad predeterminada; no existe un modelo personalizado `Usuario` en esta base.
- Las maquetas no guardan cambios ni aplican autorización. Están conectadas `/` y `/login/`; las demás aplicaciones solo declaran namespaces reservados, sin rutas operativas.
- La autenticación no está implementada para la maqueta. Su pantalla lo advierte, deshabilita el formulario y la vista rechaza POST.
- Las pruebas del esqueleto verifican rutas y representación HTTP, no CRUD ni reglas de negocio.

## Fuera de esta evaluación propuesta

Actividades, evidencias, compromisos, transacciones de negocio, flujos de estados y tableros calculados quedan para la evaluación siguiente. Sus carpetas o pantallas no significan funcionalidad disponible.

La auditoría del administrador de Django es propia del administrador, no un CRUD manual ni una auditoría de negocio completa. La auditoría de negocio queda planificada, no implementada.

## Acuerdos necesarios

Validar con el profesor las seis entidades, bajas de usuarios y pruebas exigidas. Acordar identidad, delegación global y matriz de permisos antes de modelos o migraciones iniciales. Consultar [datos](diccionario-datos.md), [permisos](roles-permisos.md) y [pruebas](plan-pruebas.md).
