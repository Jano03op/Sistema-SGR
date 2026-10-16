# Recuperación de contraseña y correo

Desde `/login/`, elegir **¿Olvidaste tu contraseña?**, ingresar el correo y seguir el enlace recibido. Permite recuperar el acceso sin una sesión iniciada; no reemplaza el cambio de contraseña de Mi cuenta.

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
- Se aplican CSRF y validadores de contraseña de Django. Los fallos de envío se registran en el servidor sin revelar la existencia de la cuenta en la respuesta; la pantalla de confirmación no garantiza entrega.
- En producción se necesita HTTPS, `DEBUG=False`, hosts estrictos y configuración segura del proxy. El enlace usa el host validado y el protocolo de la solicitud. No configurar confianza en cabeceras de proxy sin controlar quién las envía.
- Pendiente antes de producción: limitar solicitudes y abuso, evaluar enumeración temporal y verificar la entrega real. La consola imprime enlaces sensibles: solo usarla en desarrollo controlado.

## Despliegue acordado como propuesta

AWS Academy Learner Lab permite Beanstalk (Nginx/Gunicorn/WSGI), RDS MySQL y S3. Propuesta: base RDS independiente y no pública, bucket S3 privado para evidencias Funcionario/Delegado y enlaces firmados tras autorizar acceso. Usar `LabRole`/`LabInstanceProfile`; regiones `us-east-1` o `us-west-2`. Esta implementación **no crea infraestructura ni cambia SQLite a MySQL**.

Los recursos persisten entre sesiones, pero EC2 se detiene y RDS puede seguir cobrando; el presupuesto se actualiza con retraso y agotarlo puede eliminar recursos. No usar el laboratorio como alojamiento permanente ni guardar allí el único respaldo.
