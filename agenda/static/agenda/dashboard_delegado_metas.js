(() => {
  for (const form of document.querySelectorAll('form[data-metas-reactivo]')) {
    form.addEventListener('change', ({ target }) => {
      if (target.matches('select, input[type="checkbox"]')) form.requestSubmit();
    });
  }

  const input = document.getElementById('metas-busqueda');
  if (!input) return;
  const controls = input.closest('.metas-busqueda');
  const status = controls.querySelector('[role="status"]');
  const list = document.getElementById('metas-prioridades');
  const normalize = (text) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('es').trim();
  const rows = Array.from(list.children, (row) => ({ row, name: normalize(row.querySelector('.metas-prioridad-nombre').textContent) }));

  function filter() {
    const query = normalize(input.value);
    let matches = 0;
    for (const { row, name } of rows) {
      row.hidden = !name.includes(query);
      if (!row.hidden) matches++;
    }
    list.scrollTop = 0;
    status.textContent = !query ? '' : matches === 0 ? 'No hay ítems que coincidan.' : `${matches} de ${rows.length} ítems`;
  }

  input.addEventListener('input', filter);
  filter();
  controls.hidden = false;
})();
