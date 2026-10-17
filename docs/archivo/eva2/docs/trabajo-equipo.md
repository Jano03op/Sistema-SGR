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
- El contrato vigente de identidad y sus migraciones están implementados. Coordinar nuevas relaciones con [integración de Cuentas](integracion-cuentas.md) antes de generar migraciones; la demostración manual usa una base nueva aislada, no datos compartidos existentes.
- No editar migraciones ajenas o compartidas sin coordinación. Después del acuerdo, versionar migraciones del módulo y revisar dependencias entre aplicaciones.
- Settings y URLs raíz requieren revisión del responsable compartido. Cada aplicación propone sus rutas con namespace propio; Cuentas ya publica acceso, inicio, salida POST y CRUD exclusivo de Administrador activo, según el README.
- No inventar rutas operativas para menús pendientes. El acceso y CRUD de usuarios existen; los demás tableros y acciones de negocio siguen pendientes.

## Entrega para continuar por aplicación

| Aplicación | Contrato disponible | Trabajo del propietario, todavía pendiente |
|---|---|---|
| Cuentas | Identidad, contrato en `cuentas.contratos`, acceso, revocación y servicios de usuarios | Revisar políticas de autenticación y permisos de nuevas operaciones; no sustituir servicios por escrituras directas |
| Organización | Delegacion/Cargo mínimos y preparación ficticia optativa | Desarrollar su CRUD y acordar las reglas de mantenimiento; no presumir nombres únicos |
| Indicadores | Propuestas de Item, Periodo y Meta en el diccionario | Acordar e implementar sus modelos, migraciones y operaciones |
| Agenda / Actividades | Estructura y marcadores de interfaz | Definir alcance y permisos antes de implementar |

Para probar todos los roles desde una instalación nueva, seguir la demostración explícita del README. El comando de catálogos solo crea dos muestras ficticias con DEBUG y confirmación; no crea cuentas ni desarrolla Organización por su propietario. No ejecutarlo concurrentemente ni utilizar datos reales. La asignación de responsables sigue pendiente y no se amplía la autoridad del Coordinador por disponer de catálogos.

## Unidad de trabajo revisable

Usar [plantilla de tarea](plantillas/tarea.md) y [plantilla de PR](../../../../.github/pull_request_template.md). Definir alcance, contrato, pruebas y archivos antes de escribir; incluir pruebas y documentos con el comportamiento correspondiente.

La etapa RED es un punto de observación, no una entrega funcional independiente. La sesión principal controla Git, revisión y publicación privada en `Jano03op/Sistema-SGR` con `Jano03op`; el escritor no ejecuta esas operaciones.

## Revisión mínima

Confirmar alcance aprobado, identidad acordada, reglas documentadas, evidencia reproducible y ausencia de secretos. No copiar bases, claves ni DOCX al repositorio. Mantener pendientes explícitos en lugar de declarar validaciones inexistentes.
