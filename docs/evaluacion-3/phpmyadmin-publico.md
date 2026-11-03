# phpMyAdmin público: preparación y acceso

La publicación propuesta es <https://54.83.57.24/phpmyadmin/>; no está
confirmada hasta aplicar y comprobarla desde fuera. No hay filtro de IP: la
entrada tiene autenticación HTTP Basic y luego login SQL por cookie. El usuario
Basic `sgr_panel` es distinto del usuario SQL `sgr_viewer`, limitado a lectura.
No compartir el archivo PEM, credenciales root ni usar escritura.

El operador debe revisar y transferir el helper verificado sin incluir secretos.
En el host existente, ejecutar una sola vez como root tras revisión:

```sh
sudo bash publish_phpmyadmin.sh --plan 54.83.57.24
sudo bash publish_phpmyadmin.sh --render-config 54.83.57.24
sudo bash publish_phpmyadmin.sh 54.83.57.24
```

`--render-config` muestra las ubicaciones Nginx y la política PHP, sin secretos
ni cambios. El apply conserva el contenedor anterior detenido y renombrado, y
una copia del Nginx anterior. Ante un fallo intenta restaurar ambos; verificar
los servicios y diagnosticar antes de cualquier recuperación manual o reintento.
Los artefactos existentes impiden repetir el procedimiento a ciegas. No modifica
la base ni sus permisos, ni publica su puerto.

Solo en una sesión privada del operador, consultar con
`sudo less /etc/sgr/phpmyadmin-panel.env` la credencial Basic y con
`sudo less /etc/sgr/phpmyadmin-reader.env` la credencial SQL. Entregarlas por
un canal seguro autorizado, no en chat, capturas ni registros. Abrir la URL,
introducir primero `sgr_panel` y después `sgr_viewer`; verificar tablas y que
una escritura sea rechazada, sin usar root. No afirmar acceso público hasta
comprobar TLS, ambas capas y la restricción SQL externamente.
