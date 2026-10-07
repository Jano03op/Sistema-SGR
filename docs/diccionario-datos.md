# Diccionario de datos propuesto

Este contrato guía el diseño pendiente; no describe tablas nuevas existentes. Los nombres y campos definitivos se revisarán con el equipo y el profesor.

## Entidades y reglas

| Entidad | Datos propuestos | Regla pendiente de implementación |
|---|---|---|
| Delegacion | Identificador, nombre | Nombre requerido; política de unicidad por acordar |
| Cargo | Identificador, nombre | Puesto laboral; no reemplaza al rol de autorización |
| Usuario | Identidad, rol, delegación, cargo, estado activo | Contrato de identidad y obligatoriedad por acordar |
| Item | Identificador, nombre, cargo | Un ítem pertenece a un Cargo; nombre requerido |
| Periodo | Identificador, nombre, inicio, fin | Inicio no posterior a fin; solapamientos por acordar |
| Meta | Identificador, ítem, periodo, objetivo, peso | Par ítem/periodo único; objetivo > 0; peso entre 0 y 100 |

## Relaciones

- `Item -> Cargo`: muchos ítems pueden corresponder a un cargo.
- `Meta -> Item` y `Meta -> Periodo`: configuración única por par.
- Meta **no lleva otra FK Cargo**: el cargo se obtiene mediante su Item.
- La suma de pesos debe ser 100 por cargo y periodo **solo al completar la configuración**. Un borrador parcial no debe confundirse con una configuración completa inválida.
- La operación de completar configuración y su validación agregada deben diseñarse con el equipo; no están implementadas.

## Identidad: decisión antes de migrar

La base usa el usuario predeterminado de Django y no define `Usuario` personalizado. La entidad Usuario de esta propuesta es conceptual hasta decidir entre mantener esa identidad con datos asociados o adoptar un modelo personalizado.

Reutilizar `accounts.User` del proyecto hermano es una opción de diseño que exige revisión de contrato y migración; no se importa silenciosamente ni se modifica ese proyecto. Cualquier elección debe documentarse antes de las migraciones iniciales de aplicaciones, incluyendo `AUTH_USER_MODEL` y referencias por `settings.AUTH_USER_MODEL` si corresponde.

La nulabilidad de rol y delegación, los usuarios globales y la relación usuario/cargo están pendientes de acuerdo. No se deduce que todos tengan delegación ni que ausencia de delegación conceda acceso global.

## Bajas y protección

Se propone permitir borrar catálogos sin referencias y usar `PROTECT` cuando existan referencias. La respuesta de formularios y HTTP ante esa protección debe probarse por separado.

Desactivar un usuario no equivale a eliminarlo. La baja admitida por la rúbrica, retención de referencias y eventual eliminación de identidad requieren validación; no se afirma una aprobación existente.
