# EVA 2: estructura inicial para el equipo

## Objetivo y autorización

Preparar la base de Joaquín en `sgr_nuevo` con documentación, plantillas y exclusiones locales; publicar en el repositorio privado `Jano03op/Sistema-SGR` usando la cuenta autorizada `Jano03op`. No implementar CRUD ni modificar el proyecto hermano `Sistema SGR`.

## Alcance y límites

- Propuesta EVA 2: Delegación, Cargo, Usuario, Ítem, Periodo y Meta; CRUD y pruebas unitarias por desarrollar.
- Actividades, evidencias y compromisos quedan para otra entrega.
- Mantener la apariencia de las maquetas y corregir únicamente riesgos y conexiones del esqueleto.
- No publicar secretos, SQLite, entornos, cachés ni archivos locales.
- No crear otro modelo de usuario ni ejecutar migraciones antes de acordar el contrato de identidad.
- Documentación propia en español profesional.

## Ruta y entrega

Ruta: delegada directa. Evidencia: preparación de escritura y varios archivos no triviales.
Rama: `equipo/eva2-inicial`. Estrategia: `exception-ok`, autorizada por el usuario al elegir «Un paquete inicial». Previsión inicial de 350–400 líneas nuevas/modificadas, ajustada a aproximadamente 440 antes de importar la maqueta preexistente. Documentación y esqueleto conforman una sola unidad de entrega inicial; no se prepara una PR.
La rama inicial será publicada como base del equipo; no se fusionarán cambios en otro repositorio.

## Tareas

- [x] T1 — Documentar alcance, datos, permisos propuestos, reparto pendiente y pruebas; preparar plantilla de tarea y PR. Incluido en `7f87cce`.
- [x] T2 — Preparar configuración sin clave incrustada, dependencias, rutas, avisos de maqueta y `.gitignore`; agregar pruebas deterministas del esqueleto. Incluido en `7f87cce`; RED y GREEN observados.
- [ ] T3 — Verificar exclusiones, configuración y pruebas; revisar candidato y publicar la base autorizada.

## Verificación

- Ejecutar `python manage.py check` y `python manage.py test` sobre el estado final.
- Para nuevas pruebas de comportamiento, observar RED antes de corregir las rutas y GREEN después; si el ejecutor no puede ejecutar comandos, registrar la limitación, sin inventar evidencia.
- Comprobar que no se versionan bases, cachés, entornos ni secretos.
- Leer estructura y documentación; no presentar pruebas de esqueleto como prueba de CRUD.
- Leer estado y evaluación nativa de revisión; respetar consentimiento por candidato.
- Confirmar identidad del commit y de la rama remota después de la publicación.

## Progreso y evidencia

- Python observado: 3.12.8; Django instalado observado: 6.1. No se han instalado paquetes.
- Cuenta GitHub observada: `Jano03op`; destino privado y vacío confirmado.
- Git inicializado; remoto autorizado configurado. Revisión nativa activada por preferencia global.
- Copia Engram pendiente: el servicio no pudo confirmar el registro de sesión.
- Documentación y ajustes de T1/T2 cerrados en la unidad inicial `7f87cce4e83c9f2b9f161bb6e571c5f15d3e04a0` (`chore: prepare initial EVA2 team scaffold`).
- RED observado por el ejecutor: cinco pruebas, cuatro fallos y un error en las rutas y contrato de maqueta.
- GREEN observado por el ejecutor: cinco pruebas aprobadas; `python manage.py check` sin incidencias.
- Comprobación del padre: `python manage.py test --verbosity 1`, cinco pruebas aprobadas y comprobación de sistema sin incidencias.
- Verificación independiente: 97 archivos de texto elegibles, sin claves privadas, tokens reales ni credenciales en URLs detectados. `.env.example` y prueba contienen valores ficticios identificados. Escaneo heurístico, no garantía absoluta.
- Corrección estructural: exclusiones `/media/` y `/staticfiles/` agregadas tras detectar su ausencia. La comprobación inicial del padre de secretos falló por expresión regular inválida; el escaneo independiente posterior sí se completó.
- Evaluación nativa: `high/unassessable` por inventario sin versionar; no se infiere aprobación. Declaración del inventario y ciclo nativo pendientes.
- Revisión nativa: consentimiento concedido; START agotó el tiempo de espera sin devolver resultado. Estado desconocido, sin aprobación ni repetición. T3 queda parcialmente pendiente por esa comprobación.
- Publicación autorizada expresamente por el usuario: paquete inicial enviado a `origin/main` en `Jano03op/Sistema-SGR`. Identidad remota confirmada igual al commit inicial; repositorio privado y rama predeterminada `main` confirmados. La entrega no representa aprobación de revisión.
- El árbol del commit inicial coincide con el candidato congelado: `e91406f5a1193fe6ccf5f7ebdbd1187bbd80c651`.
- `git diff --cached --check` señaló finales CRLF del esqueleto heredado; al reconocer CRLF permaneció una advertencia de espacios en `templates/includes/_hero.html`. No se modificaron esos bytes después de congelar el candidato.
- Este registro de entrega se conserva como documentación posterior independiente; no cambia el código inicial.

## Siguiente paso

Confirmar el estado de la revisión nativa sin repetir START ni inferir aprobación. El equipo puede repartir los CRUD documentados; su implementación todavía no está realizada.
