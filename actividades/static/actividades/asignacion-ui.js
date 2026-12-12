/* T2 (S1/S5-S6): realce progresivo del cupo del destinatario en las dos
   pantallas delegadas de la asignación unificada. Al cambiar el funcionario
   elegido consulta la MISMA ruta con solo la llave ``funcionario_cupo`` que ya
   usan los enlaces de las pestañas (sin endpoints nuevos ni JSON) y actualiza
   el marcador de la píldora y los href de las pestañas leyendo la respuesta
   con DOMParser y textContent (sin inyectar HTML de la respuesta; el servidor decide el número).
   Sin JavaScript la página sigue completa: los href ya llevan la llave cuando
   el GET la trae. Las entradas sin guardar y el scroll no se tocan: no hay
   navegación ni reinicio del formulario. Las respuestas tardías de cambios
   rápidos se ignoran con un token y el aviso vive en la región aria-live de
   la píldora. */
"use strict";
(function () {
  const marca = document.querySelector("[data-asignacion-cupo]");
  if (!marca) return;
  const valor = marca.querySelector("[data-asignacion-cupo-valor]");
  const formulario = document.querySelector(".asignacion-contenido form");
  /* ``elements.item`` es el método de la colección, no el select homónimo:
     se consulta por nombre para no confundirlos. */
  const funcionario = formulario ? formulario.elements.namedItem("funcionario") : null;
  const item = formulario ? formulario.elements.namedItem("item") : null;
  const formularioItem = item ? item.form : null;
  const pestañas = document.querySelectorAll(".ui-segmented-tab");
  if (!valor || !funcionario || !pestañas.length) return;

  let ultimo = 0;
  let elegidoItem = null;

  /* T3: el servidor acota los ítems al cargo del responsable elegido. Se
     reemplazan solo las opciones que ya validó, conservando la selección
     previa cuando sigue siendo compatible. Nada se inyecta como HTML. */
  function aplicaItems(documento) {
    if (!item) return;
    const remoto = documento.querySelector(".asignacion-contenido select[name='item']");
    if (!remoto) return;
    const previo = elegidoItem !== null ? elegidoItem : item.value;
    const opciones = [...remoto.options].map((opcion) => ({
      value: opcion.value, text: opcion.textContent, selected: opcion.selected,
    }));
    item.replaceChildren(...opciones.map((opcion) => {
      const nueva = documento.createElement("option");
      nueva.value = opcion.value;
      nueva.textContent = opcion.text;
      return nueva;
    }));
    const compatible = opciones.some((opcion) => opcion.value === previo && opcion.value !== "");
    item.value = compatible ? previo : "";
    elegidoItem = item.value;
  }

  function aplica(documento) {
    const nuevoValor = documento.querySelector("[data-asignacion-cupo-valor]");
    if (!nuevoValor) return false;
    // Solo texto y atributos: nada de la respuesta se inyecta como HTML.
    valor.textContent = nuevoValor.textContent;
    aplicaItems(documento);
    documento.querySelectorAll(".ui-segmented-tab").forEach((pestaña, indice) => {
      const href = pestaña.getAttribute("href");
      if (href && pestañas[indice]) pestañas[indice].setAttribute("href", href);
    });
    return true;
  }

  async function consulta() {
    const token = ++ultimo;
    const pk = (funcionario.value || "").trim();
    const url = window.location.pathname +
      (pk ? "?funcionario_cupo=" + encodeURIComponent(pk) : "");
    try {
      const respuesta = await fetch(url, { headers: { Accept: "text/html" } });
      if (!respuesta.ok) throw new Error("cupo: HTTP " + respuesta.status);
      const cuerpo = await respuesta.text();
      if (token !== ultimo) return; // respuesta tardía de un cambio ya superado
      const documento = new DOMParser().parseFromString(cuerpo, "text/html");
      if (!documento || !aplica(documento)) throw new Error("cupo: marcador ausente");
    } catch (error) {
      if (token !== ultimo) return;
      valor.textContent = "No se pudo actualizar el cupo.";
    }
  }

  const formularioItemCambio = () => {
    if (item) elegidoItem = item.value;
  };
  if (formularioItem) formularioItem.addEventListener("change", formularioItemCambio);
  funcionario.addEventListener("change", consulta);
})();
