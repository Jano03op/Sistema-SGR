/* Tras un envío rechazado, llevar el teclado al resumen, no a cada error. */
"use strict";
const resumenIngreso = document.getElementById("ingreso-errores");
if (resumenIngreso) {
  resumenIngreso.focus();
}
