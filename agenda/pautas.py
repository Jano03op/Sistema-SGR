"""Guardado de la pauta de un cargo (pesos y metas) con las reglas del equipo."""
from django.db import transaction

from indicadores.models import Item, MetaItem


class PautaInvalida(Exception):
    def __init__(self, errores):
        self.errores = errores if isinstance(errores, list) else [errores]
        super().__init__("; ".join(self.errores))


def _entero(texto):
    try:
        return int(str(texto).strip())
    except (TypeError, ValueError):
        return None


def limpiar_filas(filas):
    if not filas:
        raise PautaInvalida("La pauta debe tener al menos un ítem.")
    errores, limpias, vistos = [], [], set()
    for i, fila in enumerate(filas, start=1):
        nombre = (fila.get("nombre") or "").strip()
        if not nombre:
            errores.append(f"Fila {i}: falta el nombre del ítem.")
            continue
        if len(nombre) > 60:
            errores.append(f"«{nombre[:20]}…»: el nombre no puede superar 60 caracteres.")
            continue
        if nombre.lower() in vistos:
            errores.append(f"El ítem «{nombre}» está repetido.")
            continue
        vistos.add(nombre.lower())
        peso, objetivo = _entero(fila.get("ponderador")), _entero(fila.get("meta"))
        if peso is None or not (1 <= peso <= 100):
            errores.append(f"«{nombre}»: el ponderador debe ser un entero entre 1 y 100.")
        if objetivo is None or objetivo < 1:
            errores.append(f"«{nombre}»: la meta debe ser un entero mayor que 0.")
        limpias.append({"nombre": nombre, "peso": peso, "objetivo": objetivo})
    if errores:
        raise PautaInvalida(errores)
    total = sum(f["peso"] for f in limpias)
    if total != 100:
        raise PautaInvalida(f"Los ponderadores deben sumar 100%. Actualmente suman {total}%.")
    return limpias


@transaction.atomic
def guardar_pauta(delegacion, cargo, periodo, filas):
    """Reemplaza la pauta de (delegación, cargo) en el período abierto.

    Cada fila es un Item de ese cargo y delegación con su MetaItem. Los ítems
    que salen de la pauta se desactivan (conservan sus actividades históricas).
    """
    if not periodo.abierto:
        raise PautaInvalida("El período no está abierto: la pauta no se puede modificar.")
    limpias = limpiar_filas(filas)

    vigentes = {
        m.item_id: m
        for m in MetaItem.objects.filter(
            periodo=periodo, item__delegacion=delegacion, item__cargo=cargo
        ).select_related("item")
    }
    existentes = {i.nombre.lower(): i for i in Item.objects.filter(delegacion=delegacion, cargo=cargo)}

    conservar = set()
    for fila in limpias:
        item = existentes.get(fila["nombre"].lower())
        if item is None:
            item = Item(nombre=fila["nombre"], cargo=cargo, delegacion=delegacion, activo=True)
            item.save()
        elif not item.activo:
            item.activo = True
            item.save(update_fields=["activo"])
        conservar.add(item.id)
        meta = vigentes.get(item.id)
        if meta:
            meta.peso, meta.objetivo = fila["peso"], fila["objetivo"]
            meta.save(update_fields=["peso", "objetivo"])
        else:
            MetaItem.objects.create(item=item, periodo=periodo, objetivo=fila["objetivo"], peso=fila["peso"])

    for item_id, meta in vigentes.items():
        if item_id not in conservar:
            item = meta.item
            meta.delete()
            item.activo = False
            item.save(update_fields=["activo"])
