/* Mejora progresiva: clona únicamente los campos autorizados por el servidor. */
(() => {
  'use strict';
  const tracking = document.getElementById('tracking');
  const history = document.getElementById('history');
  const tabs = [document.getElementById('tracking-tab'), document.getElementById('history-tab')];
  if (tracking && history && tabs.every(Boolean)) {
    const mostrar = (historico) => {
      tracking.hidden = historico;
      history.hidden = !historico;
      history.open = true;
      tabs[0].setAttribute('aria-pressed', String(!historico));
      tabs[1].setAttribute('aria-pressed', String(historico));
    };
    tabs[0].addEventListener('click', () => mostrar(false));
    tabs[1].addEventListener('click', () => mostrar(true));
    const parametros = new URLSearchParams(window.location.search);
    mostrar(['pagina', 'codigo', 'item', 'estado', 'funcionario'].some((clave) => parametros.get(clave)));
  }
  const panel = document.getElementById('tubo-ficha');
  if (!panel) return;
  const contenido = panel.querySelector('.tubo-ficha-contenido');
  const botones = Array.from(document.querySelectorAll('.agenda-tubo .tubo-select'));
  if (!contenido || !botones.length) return;

  function seleccionar(boton) {
    const ficha = document.getElementById(boton.dataset.ficha);
    if (!(ficha instanceof HTMLTemplateElement)) return;
    contenido.replaceChildren(ficha.content.cloneNode(true));
    panel.hidden = false;
    botones.forEach((opcion) => {
      const activa = opcion === boton;
      opcion.setAttribute('aria-pressed', String(activa));
      opcion.closest('tr').classList.toggle('tubo-seleccionada', activa);
    });
  }

  botones.forEach((boton) => {
    boton.addEventListener('click', () => seleccionar(boton));
    boton.hidden = false;
    boton.parentElement.querySelector('.tubo-titulo-sin-js').hidden = true;
  });
  seleccionar(botones[0]);
})();
