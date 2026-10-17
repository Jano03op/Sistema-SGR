# Trazabilidad de la app `actividades`

Responsable: Matias Codoceo. Rama: `feature/Actividades`.
Cada regla del sistema se enlaza con el código que la cumple, la prueba que la comprueba y el commit donde quedó.

## Resultado

- Comando: `python manage.py test actividades` con `DJANGO_DEBUG=1` y `DJANGO_DB_NAME=":memory:"`.
- Resultado: 67 pruebas, todas OK.
- Pruebas por archivo: `test_validadores`, `test_actividad`, `test_evidencia`, `test_vistas` (en `actividades/tests/`).
- Método: primero las pruebas (RED) y después el código. Commits RED: `dee3ec2` (modelos) y `b23e03a` (vistas).

## Regla, prueba y commit

| # | Regla | Código | Prueba | Commit |
|---|---|---|---|---|
| 1 | Solo un Funcionario registra; el ítem debe estar activo y ser de su cargo y su delegación; la fecha cae en un período abierto; descripción obligatoria | `models.py` | `test_actividad::CrearActividad` | `7447458` |
| 2 | Código `ACT-AAAA-NNNNNN` único e inmutable | `models.py` | `test_actividad::CodigoDeActividad` | `7447458` |
| 3 | Foto máx. 5 MB y solo JPG, PNG o WEBP; teléfono con formato razonable | `validadores.py` | `test_validadores` | `c6beb94` |
| 4 | Una evidencia por actividad; nace pendiente y sin validador | `models.py` | `test_evidencia::EstadoInicial` | `acf2e0a` |
| 5 | Aprobar o rechazar; rechazar exige motivo; cada decisión queda en el historial | `models.py` | `test_evidencia::Aprobar`, `Rechazar` | `acf2e0a` |
| 6 | Solo valida el Delegado activo de la misma delegación (se relee de la BD) | `models.py`, `permisos.py` | `test_evidencia::QuienPuedeValidar` | `acf2e0a` |
| 7 | Una evidencia resuelta no se resuelve dos veces (409 en la vista) | `models.py`, `views.py` | `test_evidencia::NoSeResuelveDosVeces`, `test_vistas::Validar` | `acf2e0a`, `b299383` |
| 8 | El dueño corrige solo la foto de una rechazada y vuelve a pendiente | `models.py`, `views.py` | `test_evidencia::Corregir`, `test_vistas::Corregir` | `acf2e0a`, `d69356f` |
| 9 | El historial de validaciones solo se agrega: no se edita ni se borra | `models.py` | `test_evidencia::HistorialInmutable` | `acf2e0a` |
| 10 | Solo las evidencias aprobadas cuentan: `Actividad.aprobadas_de(funcionario, item, periodo)` | `models.py` | `test_actividad::AvanceDesdeActividades` | `7447458`, `acf2e0a` |
| 11 | Anónimo va al acceso; rol incorrecto recibe 403; las escrituras exigen CSRF | `permisos.py`, `views.py` | `test_vistas::Accesos` | `6537fd1`, `ec2f942` |
| 12 | Registrar crea Actividad y Evidencia en una sola transacción; el funcionario sale de la sesión | `formularios.py`, `views.py` | `test_vistas::Registrar` | `3fc5206`, `d69356f` |
| 13 | El Funcionario ve solo lo suyo, con estado y motivo de rechazo | `views.py`, plantilla | `test_vistas::MisActividades` | `d69356f`, `a718198` |
| 14 | El Delegado ve la cola, el detalle y el historial solo de su delegación | `views.py`, plantillas | `test_vistas::ColaDeValidacion`, `Validar`, `HistorialDeValidaciones` | `b299383`, `a718198`, `3b1535d` |
| 15 | La foto se entrega por una vista con permiso (dueño o Delegado); fuera de alcance da 404; sin `MEDIA_URL` | `views.py`, `settings.py` | `test_vistas::ArchivoDeEvidencia` | `b299383`, `429c43e`, `9759907` |

## Commits de la rama, por tema

| Tema | Commits |
|---|---|
| Dependencia temporal de indicadores (equivale a `845e3cb` traído con cherry-pick) | `60d0288` |
| Pruebas RED y validadores | `dee3ec2`, `c6beb94` |
| Modelos Actividad, Evidencia y Validacion | `7447458`, `acf2e0a` |
| Pruebas RED de vistas | `b23e03a` |
| Permisos, rutas y formularios | `6537fd1`, `ec2f942`, `3fc5206` |
| Vistas del Funcionario y del Delegado | `d69356f`, `b299383` |
| Plantillas y enlaces | `a718198`, `3b1535d`, `9759907` |
| Archivos compartidos (Pillow y `MEDIA_ROOT`) | `aad9236`, `429c43e` |
| Documentación | `f8d3f3f` |

Nota: `config/urls.py` (include de `actividades.urls`) quedó dentro de los commits de rutas y vistas.

## Dependencias y archivos compartidos

- `indicadores`: se usan `Item` (`cargo`, `delegacion`, `activo`) y `Periodo` (`fecha_inicio`, `fecha_fin`, `abierto`). Dependencia de migración: `indicadores.0001_initial`. Es temporal hasta que `indicadores` llegue a `main`.
- Archivos compartidos tocados: `config/urls.py`, `config/settings.py` (`MEDIA_ROOT`), `requirements.txt` (`Pillow>=12.3,<13`).
- Los menús (`nav_*.html`) los organiza el responsable de organización: no se tocaron.

## Limitaciones conocidas

- No hay búsqueda por código (HU-10).
- Corregir solo reenvía la foto, no edita los textos.
- Atención social con tres gestiones (RF-015 / HU-03) no está implementada.
- `ingresa_agenda` no genera compromiso porque la agenda está vacía.
- Sin antivirus ni retención de fotos (RNF-017).
- La auditoría cubre solo el historial de validaciones.
- No hay prueba de concurrencia.
- Los menús no están conectados.
