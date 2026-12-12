"""Presentación del T2 (S1/S5-S6) para las dos pantallas delegadas unificadas.

Solo presentación: el cupo se consulta con el ``resumen_cupo_diario`` canónico
(lectura pura, nunca inicializa ni modifica el contador), el PK del GET se
valida contra el queryset vigente del campo ``funcionario`` del formulario (un
PK ajeno o fabricado no consulta ni reporta cupo) y la etiqueta del option
vacío se cambia solo en la instancia del formulario de la petición. Se invoca
únicamente desde ``views.asignar`` y desde
``vistas_solicitudes._alta_compromiso`` en la entrada delegada separada; las
rutas propias y legadas conservan su contexto y su marcado.
"""
from django import forms

from .cupos import resumen_cupo_diario

ETIQUETA_VACIA = "Seleccione una opción"
# Cota defensiva del parseo: el identificador es un entero positivo que cabe en
# un PK entero de la base; cualquier otra cosa se descarta sin consultar.
PK_MAXIMO = 9_223_372_036_854_775_807


def pk_acotado(valor):
    """Parsear un identificador positivo del GET/POST sin excepciones."""
    texto = str(valor).strip()
    if not texto.isascii() or not texto.isdecimal() or len(texto) > 19:
        return None
    pk = int(texto)
    return pk if 0 < pk <= PK_MAXIMO else None


def seleccion_autorizada(request, queryset):
    """PK del destinatario elegido que pertenece al queryset actual del formulario.

    GET usa la llave ``funcionario_cupo`` que ya llevan los enlaces de las
    pestañas; POST usa el ``funcionario`` enviado. Un PK no asignable o mal
    formado devuelve ``None``: no hay consulta de cupo ni número supuesto.
    """
    valor = (request.POST.get("funcionario") if request.method == "POST"
             else request.GET.get("funcionario_cupo"))
    pk = pk_acotado(valor)
    if pk is not None and hasattr(queryset, "filter") and queryset.filter(pk=pk).exists():
        return pk
    return None


def contexto_cupo(request, queryset):
    """``{cupo, funcionario_cupo_id}`` del destinatario autorizado.

    Sin selección autorizada devuelve ``{}``: la píldora queda con su aviso
    neutro y los href de las pestañas sin query, tal como en el GET simple.
    """
    pk = seleccion_autorizada(request, queryset)
    if pk is None:
        return {}
    return {"cupo": resumen_cupo_diario(pk), "funcionario_cupo_id": pk}


def localiza_opcion_vacia(form):
    """S5: cambia solo la etiqueta del option vacío de los select del formulario.

    ``ModelChoiceField.empty_label`` y la primera opción vacía de un
    ``ChoiceField`` de modelo con ``choices``. Los valores, los ``required`` y
    los errores del formulario no se tocan. La mutación es por instancia: el
    formulario de la petición conserva el cambio y la clase del módulo de
    formularios queda intacta.
    """
    for campo in form.fields.values():
        if hasattr(campo, "empty_label"):
            campo.empty_label = ETIQUETA_VACIA
        elif isinstance(campo.widget, forms.Select) and hasattr(campo, "choices"):
            campo.widget.choices = [
                (valor, ETIQUETA_VACIA if valor == "" else etiqueta)
                for valor, etiqueta in campo.choices
            ]
