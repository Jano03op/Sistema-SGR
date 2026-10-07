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

- [ ] T1 — Documentar alcance, datos, permisos propuestos, reparto pendiente y pruebas; preparar plantilla de tarea y PR.
- [ ] T2 — Preparar configuración sin clave incrustada, dependencias, rutas, avisos de maqueta y `.gitignore`; agregar pruebas deterministas del esqueleto.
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
- Documentación y ajustes de T1/T2 preparados; cierre de unidades pendiente del commit.
- RED observado por el ejecutor: cinco pruebas, cuatro fallos y un error en las rutas y contrato de maqueta.
- GREEN observado por el ejecutor: cinco pruebas aprobadas; `python manage.py check` sin incidencias.
- Comprobación del padre: `python manage.py test --verbosity 1`, cinco pruebas aprobadas y comprobación de sistema sin incidencias.
- Verificación independiente: 97 archivos de texto elegibles, sin claves privadas, tokens reales ni credenciales en URLs detectados. `.env.example` y prueba contienen valores ficticios identificados. Escaneo heurístico, no garantía absoluta.
- Corrección estructural: exclusiones `/media/` y `/staticfiles/` agregadas tras detectar su ausencia. La comprobación inicial del padre de secretos falló por expresión regular inválida; el escaneo independiente posterior sí se completó.
- Evaluación nativa: `high/unassessable` por inventario sin versionar; no se infiere aprobación. Declaración del inventario y ciclo nativo pendientes.
- Publicación y commits: pendientes; no se ha enviado contenido a GitHub.

## Siguiente paso

Registrar el paquete inicial en un commit, atender la revisión nativa y publicar únicamente el inventario confirmado. Las exclusiones ya fueron verificadas.
