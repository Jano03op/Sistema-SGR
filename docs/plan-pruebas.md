# Plan de pruebas y evidencia

Separar pruebas del esqueleto de pruebas de negocio pendientes. No se declara porcentaje de cobertura ni resultados CRUD sin ejecución verificable.

## Esqueleto: contrato inmediato

`cuentas/tests.py` utiliza `SimpleTestCase`: no crea base de pruebas y prohíbe consultas a base de datos por defecto. El cliente Django comprueba integración de rutas, vistas y plantillas, no un navegador ni reglas de modelos.

| Caso | Contrato del esqueleto |
|---|---|
| Reversión `cuentas:login` | `/login/` |
| Portada pública | HTTP 200, plantilla y enlace `/login/` |
| Página de login | HTTP 200, plantilla y navegación pública conectada |
| Aviso de maqueta | Texto “Autenticación no implementada” y formulario deshabilitado |
| Envío de credenciales ficticias | HTTP 405, sin redirección ni cookie de sesión autenticada |

El cliente de pruebas omite comprobación CSRF por defecto: el 405 prueba la restricción de métodos de la vista. En una petición real sin token CSRF, el middleware puede responder 403 antes de llegar a la vista; ninguno de esos resultados autentica al usuario.

## Secuencia de evidencia

1. Agregar pruebas sin modificar archivos de ejecución (etapa 1).
2. Ejecutar `python manage.py test cuentas --verbosity 1` y conservar el RED real.
3. La sesión principal observa RED antes de autorizar las correcciones de ejecución.
4. Corregir únicamente el esqueleto autorizado en etapa 2.
5. Ejecutar `python manage.py check` y `python manage.py test --verbosity 1` y registrar resultados exactos.

Un error del ejecutor no equivale a RED; si no se pueden ejecutar comandos, registrar el bloqueo. No normalizar archivos después del candidato verificado.

## Matriz de reglas por desarrollar

| Unidad propuesta | Pruebas unitarias de reglas previstas |
|---|---|
| Delegacion y Cargo | Campos requeridos y unicidad que se acuerde |
| Usuario | Identidad, estado activo y obligatoriedad acordada |
| Item | Campos requeridos y pertenencia a cargo |
| Periodo | Orden de fechas y política de solapamiento acordada |
| Meta | Objetivo positivo, límites de peso y suma 100 solo al completar |

Las pruebas puras de validación se separarán de integración ORM/DB: unicidad ítem/periodo, referencias y `PROTECT` necesitan evidencia de persistencia. HTTP debe probar formularios, errores, operaciones y permisos aprobados; no se simulará un CRUD para aparentar cobertura.

## Registro de cada ejecución

Anotar comando, entorno, fecha, salida resumida exacta, código de salida y casos pendientes. “Planificado”, “bloqueado” y “ejecutado” no son intercambiables. Las pruebas de negocio siguen planificadas.
