# API móvil (`api_movil`)

API JSON para la app Android del **Funcionario** (repositorio `app_movil`, React + Capacitor).
Reutiliza los formularios y servicios de la web, así que la app aplica las mismas reglas:
plazos de fecha, ausencias, formatos y tamaño de foto (JPG/PNG/WEBP, máx. 5 MB) y propiedad
de las actividades.

## Acceso

- Solo cuentas **activas**, con rol **Funcionario**, sin contraseña temporal y con la
  capacidad `actividades`. Las demás reciben `403` con un `codigo` que la app muestra.
- Autenticación por token: `Authorization: Bearer <token>`. La base guarda solo el SHA-256
  (`api_movil.TokenMovil`). El token vence a las `DJANGO_MOVIL_TOKEN_HORAS` (12 por defecto),
  se elimina al cerrar sesión y deja de valer si cambia `version_sesion` de la cuenta
  (por ejemplo, al desactivarla).
- Sin cookies: las vistas están exentas de CSRF y el CORS solo responde a los orígenes de la app.

## Rutas (`/api/movil/v1/`)

| Método y ruta | Qué hace |
|---|---|
| `POST sesion/` `{"correo", "clave"}` | Inicia sesión → `201 {token, expira, funcionario}`. `401 credenciales`; `403 cuenta_inactiva / rol_no_permitido / contrasena_temporal / sin_capacidad`. |
| `DELETE sesion/` | Cierra sesión (revoca el token). `204`. |
| `GET perfil/` | Datos de la persona. |
| `GET actividades/` | Últimas 200 actividades propias, con su ficha completa (acción, contacto, organización, territorio), estado `sin_evidencia / revision / aprobada / rechazada`, `motivo`, `tipoRechazo` (`foto`: el Delegado rechazó la evidencia; `datos`: pidió corregir la actividad, lo que se hace en la web) e `historial`. Solo lectura: la app no crea actividades (`POST` → `405`); se registran en la web. |
| `GET actividades/<id>/evidencia/` | Foto enviada de una actividad propia (`Cache-Control: private, no-store`). `404` si no existe o es ajena. |
| `POST actividades/<id>/evidencia/` (multipart: `foto`) | Sube la primera foto de una actividad propia o, si el Delegado la rechazó, una nueva (vuelve a revisión). `404` si está en revisión, aprobada o tiene una corrección de datos pendiente; `403 ausencia` durante una ausencia. |
| `GET compromisos/` | Compromisos del Tubo que tienen al Funcionario como responsable: estado, semáforo, plazo, fecha límite, motivo del último rechazo de la foto, `revision` e historial de movimientos. |
| `GET compromisos/<id>/foto/` | Foto enviada de un compromiso propio. |
| `POST compromisos/<id>/foto/` (multipart: `revision`, `foto`) | Envía la foto del resultado (también tras un rechazo); queda «Por verificar». `409 conflicto` si la `revision` no es la vigente o el compromiso no espera foto. |
| `GET items/` | Ítems activos del cargo y la delegación. |
| `GET cabecera/` | Delegados activos de la delegación. |

## Variables de entorno (opcionales)

| Variable | Por defecto | Uso |
|---|---|---|
| `DJANGO_MOVIL_ORIGENES` | `https://localhost, http://localhost, capacitor://localhost, http://localhost:5173, http://127.0.0.1:5173` | Orígenes CORS permitidos, separados por coma. La app Android de producción usa `https://localhost`. |
| `DJANGO_MOVIL_TOKEN_HORAS` | `12` | Duración del token. |

No hace falta definir ninguna en AWS: los valores por defecto sirven para la app.

## Desarrollo local

```powershell
$env:DJANGO_ALLOWED_HOSTS = 'localhost,127.0.0.1,10.0.2.2,<IP-del-PC>'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

- Emulador de Android: `http://10.0.2.2:8000/api/movil/v1`.
- Teléfono en la misma red: `http://<IP-del-PC>:8000/api/movil/v1` (abrir el puerto 8000 en el
  firewall solo para la red local).

## AWS (EC2)

La imagen (`deploy/aws/Dockerfile`), `.dockerignore`, `validate_release.py` y `bootstrap.sh`
incluyen `api_movil` y `beneficios`. Nginx ya envía `/api/` a Gunicorn y acepta cuerpos de
hasta 10 MB. El certificado de Let's Encrypt para la IP es de confianza pública, así que
Android lo acepta sin configuración extra.

En la app, `.env.android.local`:

```
VITE_AUTH_MODE=sgr
VITE_SGR_API_URL=https://<IP-EC2>/api/movil/v1
```

y luego `npm run android:sync` (con `https://` la app queda en `https://localhost`, sin tráfico
sin cifrar).

### Actualizar la instancia existente

`bootstrap.sh` es de **una sola ejecución**: no usarlo para actualizar. Procedimiento manual,
por el operador autorizado, con las variables SSH de la [guía EC2](evaluacion-3/despliegue-ec2-paso-a-paso.md).

1. **Local:** empaquetar y validar (paso 2 de la guía; el comando ya incluye
   `beneficios` y `api_movil`). Transferir `source.tar` y comparar hashes.

2. **EC2 — respaldo de la base antes de migrar** (queda solo para root):

   ```sh
   sudo install -d -m 700 /root/sgr-respaldos
   sudo sh -c 'docker exec sgr-db sh -c '\''exec mysqldump --single-transaction -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'\'' > /root/sgr-respaldos/antes-api-movil.sql'
   ```

3. **EC2 — construir la imagen nueva** en un directorio nuevo:

   ```sh
   sudo install -d -m 700 /root/sgr-build-movil
   sudo tar -xf /ruta/source.tar -C /root/sgr-build-movil
   sudo docker build -f /root/sgr-build-movil/deploy/aws/Dockerfile -t sgr-app:movil /root/sgr-build-movil
   ```

4. **EC2 — revisar cómo corre hoy `sgr-app`** (solo montajes y puertos, sin variables):

   ```sh
   sudo docker inspect --format '{{json .HostConfig.Binds}} {{json .HostConfig.PortBindings}} {{json .HostConfig.NetworkMode}}' sgr-app
   ```

5. **EC2 — migrar, recolectar estáticos y reemplazar el contenedor** (usar los mismos montajes
   que mostró el paso 4; estos son los de la guía):

   ```sh
   sudo docker run --rm --network sgr-private --env-file /etc/sgr/app.env sgr-app:movil python manage.py migrate --noinput
   sudo docker run --rm --env-file /etc/sgr/app.env -v /srv/sgr/static:/app/staticfiles:Z sgr-app:movil python manage.py collectstatic --noinput
   sudo docker stop sgr-app && sudo docker rename sgr-app sgr-app-anterior
   sudo docker run -d --name sgr-app --restart unless-stopped --network sgr-private \
     --env-file /etc/sgr/app.env -p 127.0.0.1:8000:8000 \
     -v /srv/sgr/media:/app/media:Z -v /srv/sgr/static:/app/staticfiles:Z sgr-app:movil
   ```

6. **Comprobar** desde fuera (sin `-k`): la web sigue en `https://<IP-EC2>/login/` y
   `curl -s -o /dev/null -w '%{http_code}\n' https://<IP-EC2>/api/movil/v1/perfil/`
   responde `401` (falta token, esperado).

7. **Si algo falla:** volver al contenedor anterior. La tabla `api_movil_tokenmovil` es nueva y
   no afecta a la web.

   ```sh
   sudo docker rm -f sgr-app && sudo docker rename sgr-app-anterior sgr-app && sudo docker start sgr-app
   ```

   Cuando todo funcione: `sudo docker rm sgr-app-anterior`.

## Pruebas

```powershell
$env:DJANGO_DB_NAME = ':memory:'; $env:DJANGO_DEBUG = '1'; $env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe manage.py test api_movil
```
