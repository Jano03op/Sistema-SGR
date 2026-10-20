/* Cambia entre el tema claro (Figma) y el oscuro (equipo). Recuerda la elección en este navegador. */
(function () {
    var CLAVE = 'sgr-tema';
    function actual() { return document.documentElement.getAttribute('data-theme') || 'claro'; }
    function marcar() {
        var t = actual();
        document.querySelectorAll('[data-tema]').forEach(function (b) {
            b.setAttribute('aria-pressed', b.getAttribute('data-tema') === t ? 'true' : 'false');
        });
    }
    function aplicar(t) {
        document.documentElement.setAttribute('data-theme', t);
        try { localStorage.setItem(CLAVE, t); } catch (e) { /* sin almacenamiento: vale solo esta página */ }
        marcar();
    }
    document.addEventListener('click', function (e) {
        var b = e.target.closest('[data-tema]');
        if (b) { aplicar(b.getAttribute('data-tema')); }
    });
    document.addEventListener('DOMContentLoaded', marcar);
    marcar();
})();
