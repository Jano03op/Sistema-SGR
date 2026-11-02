# Organizaciones comunitarias

El catálogo común conserva organizaciones y su delegación responsable. En la navegación, abra **Organizaciones comunitarias** para consultar o administrar el catálogo según su rol.

## Uso

1. Busque por nombre o filtre por estado y delegación responsable; use **Limpiar** para volver al listado completo. En pantallas pequeñas, cada organización aparece con sus datos apilados; abra **Ver ficha** para consultar los campos opcionales.
2. Cree una organización: Administrador o Coordinador elige una delegación activa; Delegado y Funcionario quedan vinculados a su propia delegación.
3. Complete la ficha opcional y edite los datos permitidos. Solo Administrador y Coordinador pueden cambiar la delegación responsable. Use **Desactivar** o **Activar** y confirme para cambiar el estado; el registro se conserva.

| Rol | Alcance |
| --- | --- |
| Administrador | Consulta y administra todo el catálogo. |
| Coordinador | Consulta y administra todo el catálogo. |
| Delegado y Funcionario | Consultan todo; administran solo los registros de su delegación activa. |
| Otros roles | Sin acceso. |

## Ficha opcional

El tipo específico puede dejarse **Sin clasificar**. También son opcionales domicilio legal, socios activos (entero no negativo), fechas de constitución e inscripción y los identificadores de texto Nº REG. P.J. y REG. DIR. Nº. La delegación responsable representa el territorio. Los registros anteriores permanecen sin clasificar y con la ficha vacía; no se infiere una figura legal.

## Identidad y estado

El nombre es único globalmente, incluso entre delegaciones y registros inactivos. Se ignoran mayúsculas y espacios sobrantes para comparar; los acentos se conservan. Un nombre duplicado debe corregirse o recuperarse mediante la reactivación del registro existente. No hay borrado ni importación.

La desactivación conserva los datos. La selección de organizaciones activas en gestiones futuras queda fuera de este mantenedor: aún no está vinculada a actividades ni solicitudes.

## Mantenimiento técnico

La clave única persistida es el SHA-256 del nombre normalizado con espacios colapsados y `casefold`; la restricción de base de datos protege inserciones simultáneas. Las mutaciones comprueban de nuevo la cuenta persistida bajo `_identidad_serializada` y bloquean las filas pertinentes. La migración `organizacion.0004_perfil_organizacion_comunitaria` agrega campos opcionales sin clasificar los registros existentes; verifíquela primero en una base aislada. No aplicar en una base compartida sin el proceso de despliegue correspondiente.
