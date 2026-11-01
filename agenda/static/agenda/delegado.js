'use strict';
document.addEventListener('DOMContentLoaded', function () {
  const body = document.body;
  const modeSelect = document.getElementById('navigation-mode');
  const toggleBtn = document.getElementById('navigation-toggle');
  const sidebarCollapseBtn = document.getElementById('sidebar-collapse-btn');
  const modeToggleBtn = document.getElementById('navigation-mode-toggle');
  const topNav = document.getElementById('top-navigation');
  const preference = document.getElementById('navigation-preference');

  let collapsed = false;
  let currentMode = 'sidebar';

  try {
    const saved = localStorage.getItem('sgr-delegado-navegacion');
    if (saved === 'rail' || saved === 'collapsed') {
      collapsed = true;
      currentMode = 'rail';
    } else if (saved === 'navbar' || saved === 'sidebar' || saved === 'both') {
      currentMode = saved;
    }
  } catch (error) { /* almacenamiento opcional */ }

  function update() {
    body.dataset.navigation = currentMode;
    body.classList.toggle('delegado-collapsed', collapsed);

    if (toggleBtn) {
      toggleBtn.setAttribute('aria-expanded', String(!collapsed));
      toggleBtn.setAttribute('title', collapsed ? 'Expandir barra lateral' : 'Contraer barra lateral');
    }
    if (sidebarCollapseBtn) {
      sidebarCollapseBtn.setAttribute('aria-expanded', String(!collapsed));
      sidebarCollapseBtn.setAttribute('title', collapsed ? 'Expandir barra lateral' : 'Contraer barra lateral');
    }
    if (modeToggleBtn) {
      modeToggleBtn.setAttribute('title', collapsed ? 'Modo actual: Compacto (Rail). Click para expandir' : 'Modo actual: Barra lateral completa. Click para compactar');
      const iconSidebar = modeToggleBtn.querySelector ? modeToggleBtn.querySelector('.mode-sidebar') : null;
      const iconRail = modeToggleBtn.querySelector ? modeToggleBtn.querySelector('.mode-rail') : null;
      if (iconSidebar && iconRail) {
        iconSidebar.hidden = collapsed;
        iconRail.hidden = !collapsed;
      }
    }
    if (topNav) {
      topNav.hidden = currentMode === 'sidebar';
    }
    if (modeSelect) {
      modeSelect.value = currentMode;
      if (toggleBtn) toggleBtn.hidden = currentMode === 'navbar';
      if (toggleBtn) toggleBtn.textContent = collapsed ? 'Expandir menú lateral' : 'Contraer menú lateral';
    }
  }

  function toggleCollapse() {
    collapsed = !collapsed;
    currentMode = collapsed ? 'rail' : 'sidebar';
    try {
      localStorage.setItem('sgr-delegado-navegacion', currentMode);
    } catch (e) {}
    update();
  }

  if (toggleBtn) toggleBtn.addEventListener('click', toggleCollapse);
  if (sidebarCollapseBtn) sidebarCollapseBtn.addEventListener('click', toggleCollapse);
  if (modeToggleBtn) modeToggleBtn.addEventListener('click', toggleCollapse);

  if (modeSelect) {
    modeSelect.addEventListener('change', function () {
      currentMode = modeSelect.value;
      collapsed = currentMode === 'rail';
      try { localStorage.setItem('sgr-delegado-navegacion', currentMode); } catch (e) {}
      update();
    });
  }

  if (preference) preference.hidden = false;

  update();
});
