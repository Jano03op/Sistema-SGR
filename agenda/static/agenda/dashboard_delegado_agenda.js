(() => {
  const chart = document.querySelector('.dashboard-agenda .agenda-punto')?.closest('svg');
  if (!chart) return;
  let focused = null;
  let hovered = null;
  let visible = null;

  function updateTooltip() {
    const current = hovered || focused;
    if (visible === current) return;
    visible?.classList.remove('agenda-tooltip-visible');
    current?.classList.add('agenda-tooltip-visible');
    visible = current;
  }

  const closedByWeek = new Map([...chart.querySelectorAll('.agenda-punto-cerradas')]
    .map(point => [point.dataset.semana, point]));
  for (const point of chart.querySelectorAll('.agenda-punto-creadas')) {
    const closed = closedByWeek.get(point.dataset.semana);
    if (!closed || closed.getAttribute('transform') !== point.getAttribute('transform')) continue;
    const label = `${point.dataset.fecha} · ${point.dataset.valor} creadas · ${closed.dataset.valor} cerradas`;
    for (const marker of [point, closed]) {
      marker.querySelector('.agenda-tooltip text').textContent = label;
      marker.querySelector('title').textContent = label;
      marker.setAttribute('aria-label', label);
    }
  }

  for (const point of chart.querySelectorAll('.agenda-punto[tabindex]')) {
    point.addEventListener('focus', () => { focused = point; updateTooltip(); });
    point.addEventListener('blur', () => { focused = null; updateTooltip(); });
    point.addEventListener('pointerenter', () => { hovered = point; updateTooltip(); });
    point.addEventListener('pointerleave', () => { hovered = null; updateTooltip(); });
  }
  chart.classList.add('agenda-tooltip-interactivo');
})();
