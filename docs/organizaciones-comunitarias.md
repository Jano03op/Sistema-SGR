# Organizaciones comunitarias

El catálogo común conserva organizaciones y su delegación responsable. En la navegación, abra **Organizaciones comunitarias** para consultar o administrar el catálogo según su rol.

## Uso

1. Busque por nombre o filtre por estado y delegación responsable; use **Limpiar** para volver al listado completo.
2. Administrador o Delegado puede crear una organización. El Delegado queda vinculado a su propia delegación; el Administrador elige una delegación activa.
3. Edite el nombre o, como Administrador, la delegación responsable. Use **Desactivar** o **Activar** y confirme para cambiar el estado; el registro se conserva.

| Rol | Alcance |
| --- | --- |
| Administrador | Consulta y administra todo el catálogo. |
| Delegado | Consulta todo; administra solo los registros de su delegación activa. |
| Funcionario | Consulta todo, con delegación activa; no modifica. |
| Otros roles | Sin acceso. |

## Identidad y estado

El nombre es único globalmente, incluso entre delegaciones y registros inactivos. Se ignoran mayúsculas y espacios sobrantes para comparar; los acentos se conservan. Un nombre duplicado debe corregirse o recuperarse mediante la reactivación del registro existente. No hay borrado ni importación.

La desactivación conserva los datos. La selección de organizaciones activas en gestiones futuras queda fuera de este mantenedor: aún no está vinculada a actividades ni solicitudes.

## Mantenimiento técnico

La clave única persistida es el SHA-256 del nombre normalizado con espacios colapsados y `casefold`; la restricción de base de datos protege inserciones simultáneas. Las mutaciones comprueban de nuevo la cuenta persistida bajo `_identidad_serializada` y bloquean las filas pertinentes. La migración `organizacion.0003_organizacioncomunitaria` crea una tabla nueva; verifíquela primero en una base aislada. No aplicar en una base compartida sin el proceso de despliegue correspondiente.
