# Recuperación de contraseña y correo

Desde `/login/`, elegir **¿Olvidaste tu contraseña?**, ingresar el correo y seguir el enlace recibido. Permite recuperar el acceso sin una sesión iniciada; no reemplaza el cambio de contraseña de Mi cuenta.

## Estado del cierre local

El módulo Cuentas está listo para uso local en su alcance implementado: login/logout, CRUD autorizado de usuarios, perfil y contraseña propios y recuperación con backend de consola o SMTP configurable. Se verificaron 38 pruebas focales de recuperación, Mi cuenta y configuración, además de `check` y migraciones en modo comprobación, sin aplicar cambios a bases locales. Véase el [plan de pruebas](plan-pruebas.md) para comandos y límites. No se afirma merge, despliegue ni revisión de seguridad del candidato actual.

El usuario reportó: «funciona, pero en la pantalla de cambiar contraseña salen en ingles los requisitos de la clave». Es un reporte manual, no evidencia independiente de navegador ni de entrega SMTP autenticada. La corrección renderiza el formulario de recuperación dentro del contexto español y su regresión verifica requisitos, etiquetas y errores sin filtrar el idioma a otras solicitudes.

## Integración del envío

Se reutiliza `PasswordResetView` de Django: recibe el correo, busca una cuenta activa con contraseña usable, genera el token y envía el enlace mediante el backend configurado. Gmail transporta el mensaje; Django valida el enlace y actualiza la contraseña.

- `config/settings.py`: configura `MAILERS` y lee las variables de entorno.
- `cuentas/recuperacion.py`: coordina el flujo y agrega estado activo y versión de sesión al token.
- `cuentas/urls.py`: publica las rutas de solicitud y confirmación.
- `templates/cuentas/recuperacion_email.txt` y `recuperacion_asunto.txt`: definen cuerpo y asunto.

El envío SMTP es sincrónico, usa STARTTLS y tiene un timeout de conexión/operaciones de 10 segundos; no hay cola de tareas. El enlace no contiene la contraseña. Los fallos se registran en el servidor sin cambiar la respuesta pública genérica.

## Configuración

Por defecto el mensaje aparece en la consola del servidor: no se envía por Internet. Para Gmail, definir estas variables en el entorno **del proceso Django**, sin escribir credenciales en Git, comandos compartidos ni capturas:

| Variable | Valor |
|---|---|
| `DJANGO_MAIL_MODE` | `smtp` para enviar; `console` por defecto |
| `DJANGO_SMTP_USER` | Correo completo de la cuenta dedicada |
| `DJANGO_SMTP_PASSWORD` | Contraseña de aplicación de Google; requiere verificación en dos pasos |
| `DJANGO_FROM_EMAIL` | Remitente autorizado; por defecto la cuenta SMTP |
| `DJANGO_SMTP_HOST` | `smtp.gmail.com` por defecto |
| `DJANGO_SMTP_PORT` | `587` por defecto; conexión STARTTLS obligatoria |

Reiniciar Django después de cambiar variables. No se cargan archivos `.env` automáticamente. Cambiar cuenta y contraseña de aplicación no requiere modificar el flujo. Gmail personal no requiere contratar Workspace, pero tiene límites y no es un servicio de correo masivo.

## Comportamiento y límites

- Solo se envía a cuentas activas con contraseña usable. Una dirección desconocida recibe la misma respuesta pública; el tiempo de respuesta no está igualado.
- El enlace vence en una hora, se invalida al cambiar contraseña y no revive al desactivar/reactivar la cuenta. Abrirlo no cambia datos ni inicia sesión automáticamente.
- El cambio guarda solo la contraseña e invalida sesiones anteriores en su próxima solicitud. El token se vuelve a verificar bajo protección de escritura.
- Los cuatro requisitos de contraseña, las etiquetas y los errores del formulario de recuperación se muestran en español usando las traducciones de Django, sin cambiar el idioma de otras solicitudes.
- Se aplican CSRF y validadores de contraseña de Django. Los fallos de envío se registran en el servidor sin revelar la existencia de la cuenta en la respuesta; la pantalla de confirmación no garantiza entrega.
- En producción se necesita HTTPS, `DEBUG=False`, hosts estrictos y configuración segura del proxy. El enlace usa el host validado y el protocolo de la solicitud. No configurar confianza en cabeceras de proxy sin controlar quién las envía.
- Pendiente antes de producción: limitar solicitudes y abuso, evaluar enumeración temporal y verificar la entrega real. La consola imprime enlaces sensibles: solo usarla en desarrollo controlado.

## Pendientes de producción (fuera del cierre local)

No bloquean este cierre local, pero sí requieren validación antes de publicar: entrega SMTP real con configuración privada, recorrido en navegador y accesibilidad, HTTPS y configuración segura del servidor, controles de abuso y evaluación de enumeración temporal. MySQL y concurrencia productiva tampoco están acreditados. No se añaden aquí políticas de sesión, límites de intentos ni infraestructura AWS.

## Despliegue acordado como propuesta

AWS Academy Learner Lab permite Beanstalk (Nginx/Gunicorn/WSGI), RDS MySQL y S3. Propuesta: base RDS independiente y no pública, bucket S3 privado para evidencias Funcionario/Delegado y enlaces firmados tras autorizar acceso. Usar `LabRole`/`LabInstanceProfile`; regiones `us-east-1` o `us-west-2`. Esta implementación **no crea infraestructura ni cambia SQLite a MySQL**.

Los recursos persisten entre sesiones, pero EC2 se detiene y RDS puede seguir cobrando; el presupuesto se actualiza con retraso y agotarlo puede eliminar recursos. No usar el laboratorio como alojamiento permanente ni guardar allí el único respaldo.
