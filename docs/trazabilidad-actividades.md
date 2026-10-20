# Trazabilidad de la app `actividades`

Responsable: Matias Codoceo. Rama: `feature/Actividades`. Actualizado: 17-10-2026.

Cada historia de usuario (HU) de la guía se enlaza con sus requisitos, los commits que la implementan, las pruebas que la comprueban y su resultado. Los enlaces de commit llevan a GitHub (repositorio privado del equipo).

## 1. Resultado

Las cifras siguientes son evidencia histórica de la rama remota, no una ejecución de la integración actual. La aprobación local anterior corresponde solo a `03a42ba`; la verificación global y la aprobación nativa actuales siguen pendientes. La selección actual de búsqueda, período cerrado, decisiones y navegación pasa 24 pruebas; comandos y límites en [plan de pruebas](plan-pruebas.md). No hay prueba de navegador disponible ni acreditación visual, MySQL o productiva.

- Pruebas de la app: **82, todas OK** (`python manage.py test actividades`).
- Proyecto completo después de traer `main`: **352 pruebas, todas OK** (`python manage.py test`).
- Pruebas por archivo en `actividades/tests/`: `test_validadores` 5, `test_actividad` 17, `test_evidencia` 17, `test_vistas` 28, `test_busqueda` 10, `test_periodo_cerrado` 5.
- Método: pruebas primero (RED) y código después. Commits de pruebas antes del código: [`dee3ec2`](https://github.com/Jano03op/Sistema-SGR/commit/dee3ec2), [`b23e03a`](https://github.com/Jano03op/Sistema-SGR/commit/b23e03a), [`7636ebf`](https://github.com/Jano03op/Sistema-SGR/commit/7636ebf) y [`5f7675c`](https://github.com/Jano03op/Sistema-SGR/commit/5f7675c).

## 2. Matriz por historia de usuario

| HU | Prio. | Requisitos | Tarea o commits | Casos de prueba | Resultado | Responsable | Evidencia |
|---|---|---|---|---|---|---|---|
| HU-01 Registro de actividades | P1 | RF-009, RF-010, RF-014, RF-022 | [`7447458`](https://github.com/Jano03op/Sistema-SGR/commit/7447458), [`3fc5206`](https://github.com/Jano03op/Sistema-SGR/commit/3fc5206), [`d69356f`](https://github.com/Jano03op/Sistema-SGR/commit/d69356f), [`a718198`](https://github.com/Jano03op/Sistema-SGR/commit/a718198) | `test_actividad::CrearActividad`, `test_vistas::Registrar`, `test_vistas::MisActividades`, `test_actividad::AvanceDesdeActividades` | Parcial: registra y entrega lo aprobado con `Actividad.aprobadas_de`; el cálculo del avance no existe todavía | Matias Codoceo | Commits enlazados y pruebas citadas |
| HU-09 Registro de evidencia fotográfica | P1 | RF-012, RNF-017 | [`c6beb94`](https://github.com/Jano03op/Sistema-SGR/commit/c6beb94), [`acf2e0a`](https://github.com/Jano03op/Sistema-SGR/commit/acf2e0a), [`b299383`](https://github.com/Jano03op/Sistema-SGR/commit/b299383), [`429c43e`](https://github.com/Jano03op/Sistema-SGR/commit/429c43e), [`aad9236`](https://github.com/Jano03op/Sistema-SGR/commit/aad9236), [`9759907`](https://github.com/Jano03op/Sistema-SGR/commit/9759907) | `test_validadores`, `test_evidencia::EstadoInicial`, `test_vistas::ArchivoDeEvidencia`, `test_vistas::Registrar` | Cumple; RNF-017 parcial (ver limitaciones) | Matias Codoceo | Commits enlazados y pruebas citadas |
| HU-10 Generación de códigos verificadores | P1 | RF-011 | [`7447458`](https://github.com/Jano03op/Sistema-SGR/commit/7447458), [`7636ebf`](https://github.com/Jano03op/Sistema-SGR/commit/7636ebf), [`8c5af17`](https://github.com/Jano03op/Sistema-SGR/commit/8c5af17) | `test_actividad::CodigoDeActividad`, `test_busqueda` (10 pruebas) | Cumple | Matias Codoceo | Commits enlazados y pruebas citadas |
| HU-11 Validación de actividades | P1 | RF-013, RF-014, RF-036 | [`acf2e0a`](https://github.com/Jano03op/Sistema-SGR/commit/acf2e0a), [`b299383`](https://github.com/Jano03op/Sistema-SGR/commit/b299383), [`a718198`](https://github.com/Jano03op/Sistema-SGR/commit/a718198), [`3b1535d`](https://github.com/Jano03op/Sistema-SGR/commit/3b1535d), [`5f7675c`](https://github.com/Jano03op/Sistema-SGR/commit/5f7675c), [`c97a9ae`](https://github.com/Jano03op/Sistema-SGR/commit/c97a9ae) | `test_evidencia` (Aprobar, Rechazar, QuienPuedeValidar, NoSeResuelveDosVeces, Corregir, HistorialInmutable), `test_vistas` (Validar, ColaDeValidacion, HistorialDeValidaciones, Corregir), `test_periodo_cerrado` | Cumple con supuestos; RF-036 parcial (solo historial de validaciones) | Matias Codoceo | Commits enlazados y pruebas citadas |
| HU-03 Registro de servicios entregados | P2 | RF-004, RF-015 | — | — | No implementada | — | Declarada en limitaciones |

## 3. Detalle por criterio de aceptación

### HU-01 Registro de actividades

| Criterio | Prueba | Estado |
|---|---|---|
| El funcionario autenticado registra una actividad completa y se guardan fecha, descripción, acción, contacto e ítem | `test_vistas::Registrar::test_registro_valido_crea_actividad_y_evidencia_pendiente`, `test_actividad::CrearActividad` | Cumple |
| El historial permanece disponible según los permisos del usuario | `test_vistas::MisActividades::test_lista_solo_las_propias_con_su_estado`; el Delegado consulta por cola, historial de validaciones y búsqueda por código | Cumple |
| Al aprobarse la evidencia, la actividad aporta una sola vez al avance | `test_actividad::AvanceDesdeActividades::test_aprobar_tras_correccion_cuenta_una_sola_vez` | Parcial: la app entrega el dato; el indicador de avance es de otra parte del sistema |

### HU-09 Registro de evidencia fotográfica

| Criterio | Prueba | Estado |
|---|---|---|
| Un archivo permitido queda vinculado al código de la actividad | `test_evidencia::EstadoInicial::test_una_actividad_tiene_una_sola_evidencia`, `test_vistas::Registrar` | Cumple |
| Un usuario autorizado puede ver la evidencia | `test_vistas::ArchivoDeEvidencia::test_dueno_y_delegado_de_la_delegacion_reciben_la_imagen`, `::test_los_demas_no_acceden` | Cumple (se visualiza; no hay botón de descarga aparte) |
| Una carga inválida (tamaño o formato) se rechaza con el motivo | `test_validadores::ValidarArchivoEvidencia`, `test_vistas::Registrar::test_un_registro_invalido_no_deja_nada_guardado` | Cumple |

### HU-10 Generación de códigos verificadores

| Criterio | Prueba | Estado |
|---|---|---|
| Cada actividad nueva recibe un código único e inmutable (`ACT-AAAA-NNNNNN`) | `test_actividad::CodigoDeActividad` | Cumple |
| La evidencia solo se vincula a una actividad existente | `test_evidencia::EstadoInicial` (una evidencia por actividad), `test_vistas::Registrar::test_un_registro_invalido_no_deja_nada_guardado` | Cumple |
| Un código conocido se busca y devuelve la actividad si el usuario está autorizado | `test_busqueda`: alcance por rol y delegación, mayúsculas y espacios, código ajeno o inexistente, 403 y acceso | Cumple |

### HU-11 Validación de actividades

| Criterio | Prueba | Estado |
|---|---|---|
| El verificador puede aprobar, rechazar o solicitar corrección | `test_evidencia::Aprobar`, `::Rechazar`, `test_vistas::Validar::test_aprobar`, `::test_rechazar_con_motivo` | Cumple con supuesto: "solicitar corrección" se implementa como rechazar con motivo y reenvío de la foto |
| La decisión registra verificador, fecha, resultado y observación | `test_evidencia::Aprobar::test_deja_registro_en_el_historial`, `::HistorialInmutable`, `test_vistas::HistorialDeValidaciones` | Cumple |
| Una rechazada muestra el motivo y no aporta hasta ser corregida y aprobada | `test_vistas::MisActividades::test_una_rechazada_muestra_motivo_y_enlace_para_corregir`, `test_evidencia::Corregir`, `test_actividad::AvanceDesdeActividades` | Cumple |

Controles asociados a HU-11: solo valida el Delegado activo de la misma delegación (`test_evidencia::QuienPuedeValidar`, `test_vistas::Validar::test_un_delegado_de_otra_delegacion_no_ve_ni_valida`); una evidencia resuelta no se resuelve dos veces (`::NoSeResuelveDosVeces`); un período cerrado no admite nuevas decisiones (`test_periodo_cerrado`).

## 4. Requisitos, reglas y escenarios cubiertos

| Referencia | Cobertura | Estado |
|---|---|---|
| RF-009, RF-010 | Registro con validación de fecha (período abierto), ítem (activo, de su cargo y delegación), teléfono y descripción | Cumple |
| RF-011, RN-010 | Código único e inmutable, relación uno a uno con la evidencia | Cumple |
| RF-012 | Foto vinculada a la actividad; conserva fecha de subida y autor (por la actividad) | Cumple |
| RF-013 | Verificador, fecha, resultado y comentario en el historial | Cumple con supuesto |
| RF-014, RN-009 | Solo las aprobadas cuentan; las rechazadas no | Cumple (dato entregado) |
| RF-022 | Avance por ítem, funcionario y período | Parcial: `Actividad.aprobadas_de`; el cálculo es de medición |
| RF-036 | Trazabilidad de cambios | Cumple en Actividades: historial de cambios (registro, asignación, modificación, entrega y corrección de evidencia, aprobación y rechazo); ver [historial-actividades.md](historial-actividades.md). No cubre otros módulos |
| RN-013, CA-10 | Un período cerrado no admite aprobar ni rechazar; reabrirlo lo permite | Cumple en validación; corregir no se bloquea |
| CA-02 | Rechazo conserva observación y no aporta puntaje hasta corrección y aprobación | Cumple |
| CA-07 | Un usuario no ve ni modifica datos de otra delegación | Cumple en esta app |
| RNF-017 | Formato JPG, PNG o WEBP, máximo 5 MB, nombres seguros, entrega protegida | Parcial |
| RF-015, HU-03, CA-04 | Atención social con tres gestiones | No implementado |

## 5. Supuestos y decisiones (por confirmar con el docente)

1. La guía nombra al actor "Verificador". Cuentas define cuatro roles (Funcionario, Delegado, Coordinador, Administrador), así que valida el Delegado activo de la misma delegación.
2. "Solicitar corrección" se resuelve como rechazar con motivo obligatorio; el dueño corrige solo la foto y la evidencia vuelve a pendiente.
3. Cada actividad tiene una única evidencia (relación uno a uno).
4. En la búsqueda por código, un código inexistente y uno fuera de alcance responden igual, para no revelar su existencia.
5. En un período cerrado no se aprueba ni se rechaza; al reabrirlo se puede resolver. Lo aprobado antes del cierre sigue contando.
6. Solo datos ficticios en pruebas y demostración.

## 6. Dependencias y archivos compartidos

- `indicadores`: se usan `Item` (`cargo`, `delegacion`, `activo`) y `Periodo` (`fecha_inicio`, `fecha_fin`, `abierto`). Esos modelos ya están en `main` (commit `845e3cb`). El commit [`60d0288`](https://github.com/Jano03op/Sistema-SGR/commit/60d0288) fue una copia temporal del mismo contenido y su contenido ya está en `main`.
- Archivos compartidos tocados: `config/urls.py` (include de `actividades.urls`), `config/settings.py` (`MEDIA_ROOT`), `requirements.txt` (`Pillow>=12.3,<13`), `docs/arquitectura.md` y `docs/desarrollo.md` (estado de actividades, commit [`5e0adea`](https://github.com/Jano03op/Sistema-SGR/commit/5e0adea) y [`1d081a1`](https://github.com/Jano03op/Sistema-SGR/commit/1d081a1)).
- Los menús de Funcionario y Delegado enlazan «Buscar por código» a `actividades:buscar_codigo` (`/actividades/buscar/`); las pruebas HTTP siguen ambos enlaces con respuesta 200 y conservan Mi cuenta/salida POST.
- Datos de la app: bloque "Actividades, evidencias y validaciones" en `docs/archivo/eva2/docs/diccionario-datos.md` (archivo histórico de EVA 2). Documentos de tarea: `docs/tareas/actividades-01-modelos.md` y `actividades-02-vistas.md`.
- Integración con `main`: merge [`28559e3`](https://github.com/Jano03op/Sistema-SGR/commit/28559e3), sin conflictos en archivos de actividades.

## 7. Limitaciones conocidas

- HU-03 y RF-015 (atención social con tres gestiones) no están implementadas.
- `ingresa_agenda` solo se guarda; no genera compromiso porque la agenda no tiene modelos (RF-016, RF-020).
- El avance, el cumplimiento y el semáforo (RF-022 a RF-028) no los calcula esta app; solo entrega las actividades aprobadas.
- Corregir solo reenvía la foto, y está permitido aunque el período esté cerrado: la evidencia queda pendiente sin poder resolverse.
- El Delegado no tiene un listado general de las actividades de su delegación; consulta por cola de validación, historial de validaciones y búsqueda por código.
- RNF-017: sin antivirus, metadatos, política de retención ni eliminación segura de fotos.
- Auditoría limitada a Actividades: el historial de cambios y el de validaciones (RF-036 cumplido aquí; RNF-008 y CA-09 siguen parciales para el resto del sistema).
- Sin prueba de concurrencia (RF-034, CA-08, HU-23).
- Búsqueda disponible desde ambos menús: Funcionario consulta propias y Delegado su delegación. Agenda continúa sin conectarse. Las pruebas de período cerrado fijan HTTP 409 y «El período de esta actividad está cerrado.» para aprobar y rechazar, conservando metadatos, historial y bytes; no añaden restricciones a cancelar o corregir.

## 8. Cómo reproducir

```powershell
$env:DJANGO_DEBUG="1"; $env:DJANGO_DB_NAME=":memory:"
python manage.py test actividades
python manage.py test
```
