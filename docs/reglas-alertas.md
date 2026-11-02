# Reglas globales de plazo

Las reglas iniciales calculan avisos de solicitudes por vencer (siete días, advertencia) y vencidas (crítica). Son globales y únicas por tipo; no crean notificaciones persistentes ni envían correos. La migración inicializa ambas en la base destino; su aplicación debe coordinarse y verificarse en una base aislada antes del despliegue.

`cargar_configuracion()` lee una instantánea inmutable por consulta de pantalla, sin caché global ni escrituras. `clasificar()` y `condiciones_plazo()` comparten la frontera: antes de hoy vencida, desde hoy hasta el último día inclusive por vencer; una solicitud realizada siempre queda como realizada. `aviso_plazo()` entrega metadatos y mensaje solo cuando la regla correspondiente está activa. Desactivar o retirar una regla no cambia la condición real; si falta la regla por vencer se usan siete días para clasificar y no se emite su aviso.

Esta entrega prepara el motor: las pantallas, filtros existentes, permisos y avisos de la mesa del delegado aún no se integran ni modifican. No cambia solicitudes, metas ni puntajes.
