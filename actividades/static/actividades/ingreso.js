/* Mejora progresiva: el servidor conserva la validación y el guardado. */
"use strict";
const formularioIngreso = document.getElementById("ingreso-form");
if (formularioIngreso) {
  const fecha = formularioIngreso.elements.fecha;
  const contacto = formularioIngreso.elements.contacto;
  const guardar = document.getElementById("ingreso-guardar");
  const tubo = document.getElementById("ingreso-tubo");
  const titulo = document.getElementById("ingreso-destino-titulo");
  const ayuda = document.getElementById("ingreso-destino-ayuda");
  const resultado = document.getElementById("ingreso-resultado");
  const actualizarDestino = () => {
    const valida = Boolean(fecha.value) && !fecha.validity.badInput;
    const futura = valida && fecha.value > formularioIngreso.dataset.hoy;
    contacto.required = futura;
    for (const grupo of formularioIngreso.querySelectorAll("[data-futuro]")) {
      // Una fecha vacía permite preparar los datos; nunca se borran al alternar.
      grupo.hidden = valida && !futura;
      for (const control of grupo.querySelectorAll("input, select, textarea")) {
        control.disabled = valida && !futura;
      }
    }
    for (const grupo of formularioIngreso.querySelectorAll("fieldset")) {
      const campos = Array.from(grupo.querySelectorAll(".ingreso-campo"));
      grupo.hidden = campos.length > 0 && campos.every((campo) => campo.hidden);
    }
    guardar.hidden = futura;
    tubo.textContent = futura ? "Ingresar solicitud al Tubo" : "Guardar e ingresar al Tubo";
    tubo.classList.toggle("sec", !futura);
    titulo.textContent = !valida ? "Elija una fecha para definir el destino" :
      futura ? "Solicitud futura" : "Actividad realizada";
    ayuda.textContent = !valida ? "Ingrese una fecha válida. El servidor revisará el plazo de carga." :
      futura ? "Se ingresará en el Tubo con esta fecha límite. Contacto obligatorio; datos municipales opcionales." :
        "Se registrará con código automático. Los datos municipales solo se usan en solicitudes futuras.";
    resultado.textContent = futura ? "Ingresar solicitud no crea una actividad cumplida ni suma a las metas." :
      "Guardar actividad: solo en Mis actividades. Guardar e ingresar al Tubo: también visible en el Tubo. Solo la evidencia aprobada suma a las metas.";
  };
  fecha.addEventListener("input", actualizarDestino);
  fecha.addEventListener("change", actualizarDestino);
  actualizarDestino();
}
/* Foco solo después de un envío rechazado, nunca al cambiar la fecha. */
const resumenIngreso = document.getElementById("ingreso-errores");
if (resumenIngreso) resumenIngreso.focus();
