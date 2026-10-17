(function () {
    function abrir(id, disparador) {
        var m = document.getElementById(id);
        if (!m) { return; }
        if (disparador) {
            var form = m.querySelector('form[data-dinamico]');
            if (form && disparador.getAttribute('data-form-action')) {
                form.setAttribute('action', disparador.getAttribute('data-form-action'));
            }
            m.querySelectorAll('[data-slot="titulo"]').forEach(function (el) {
                el.textContent = disparador.getAttribute('data-titulo') || '';
            });
        }
        m.classList.add('open');
    }
    function cerrar(m) { if (m) { m.classList.remove('open'); } }

    document.addEventListener('click', function (e) {
        var t = e.target.closest('[data-toggle-target]');
        if (t) {
            var el = document.getElementById(t.getAttribute('data-toggle-target'));
            if (el) { el.classList.toggle('hidden'); }
            return;
        }
        var ab = e.target.closest('[data-modal-open]');
        if (ab) { abrir(ab.getAttribute('data-modal-open'), ab); return; }
        var ce = e.target.closest('[data-modal-close]');
        if (ce) { cerrar(ce.closest('.modal')); return; }
        if (e.target.classList && e.target.classList.contains('modal')) { cerrar(e.target); return; }

        var aviso = e.target.closest('[data-aviso-url]');
        if (aviso && !aviso.classList.contains('leido')) {
            var meta = document.querySelector('meta[name="csrf-token"]');
            fetch(aviso.getAttribute('data-aviso-url'), {
                method: 'POST', headers: { 'X-CSRFToken': meta ? meta.content : '' }, credentials: 'same-origin'
            }).then(function (r) {
                if (!r.ok) { return; }
                aviso.classList.add('leido');
                var c = document.getElementById('contador-avisos');
                if (c) {
                    var n = parseInt(c.textContent, 10) - 1;
                    if (n > 0) { c.textContent = n; } else { c.remove(); }
                }
            });
            return;
        }

        var sw = e.target.closest('button.toggle[data-input]');
        if (sw && !sw.disabled) {
            var nuevo = sw.getAttribute('aria-checked') === 'true' ? 'false' : 'true';
            sw.setAttribute('aria-checked', nuevo);
            document.getElementById(sw.getAttribute('data-input')).value = nuevo === 'true' ? '1' : '0';
        }
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { document.querySelectorAll('.modal').forEach(cerrar); }
    });

    // Vista previa local de la foto de evidencia.
    var input = document.getElementById('archivo-evidencia');
    if (input) {
        input.addEventListener('change', function () {
            var archivo = input.files && input.files[0];
            if (!archivo) { return; }
            var lector = new FileReader();
            lector.onload = function (ev) {
                var img = document.getElementById('vista-previa');
                img.src = ev.target.result;
                img.classList.remove('hidden');
                document.getElementById('vista-vacia').classList.add('hidden');
            };
            lector.readAsDataURL(archivo);
        });
    }
})();
