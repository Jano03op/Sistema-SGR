# Trabajo del equipo y contratos compartidos

Joaquín es autor de la estructura inicial, no responsable automático de implementar todos los módulos. Asignar propietarios antes de desarrollar.

## Responsables pendientes

| Área | Responsable |
|---|---|
| Organización: Delegacion y Cargo | Por asignar |
| Cuentas: contrato de identidad | Por asignar |
| Indicadores: Item, Periodo y Meta | Por asignar |
| Revisión de settings, URLs y contratos comunes | Por asignar |
| Pruebas e integración | Por asignar |

## Contratos previos a cambios

- Cada propietario define modelos de su aplicación, con pruebas y documentación del comportamiento en la misma unidad de trabajo.
- Coordinar primero la identidad; no ejecutar `makemigrations` ni `migrate` hasta acordar el modelo de usuario y las referencias iniciales.
- No editar migraciones ajenas o compartidas sin coordinación. Después del acuerdo, versionar migraciones del módulo y revisar dependencias entre aplicaciones.
- Settings y URLs raíz requieren revisión del responsable compartido. Cada aplicación propone sus rutas con namespace propio; el contrato inicial solo publica `/` y `/login/`.
- No inventar rutas operativas para menús pendientes. Mantener avisos visibles de maqueta y no presentar autenticación o acciones como implementadas.

## Unidad de trabajo revisable

Usar [plantilla de tarea](plantillas/tarea.md) y [plantilla de PR](../.github/pull_request_template.md). Definir alcance, contrato, pruebas y archivos antes de escribir; incluir pruebas y documentos con el comportamiento correspondiente.

La etapa RED es un punto de observación, no una entrega funcional independiente. La sesión principal controla Git, revisión y publicación privada en `Jano03op/Sistema-SGR` con `Jano03op`; el escritor no ejecuta esas operaciones.

## Revisión mínima

Confirmar alcance aprobado, identidad acordada, reglas documentadas, evidencia reproducible y ausencia de secretos. No copiar bases, claves ni DOCX al repositorio. Mantener pendientes explícitos en lugar de declarar validaciones inexistentes.
