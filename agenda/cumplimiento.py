"""Aritmética pura de la agenda validada; no consulta ni modifica modelos.

Meta individual = objetivo del cargo / personal activo. El agregado es el
promedio de los totales individuales (con el tope aplicado antes de promediar).
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

CERO = Decimal('0')
CIEN = Decimal('100')


def redondear(valor):
    return int(Decimal(valor).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def porcentaje_item(avance, meta):
    return min(CIEN, Decimal(avance) / Decimal(meta) * CIEN) if meta > 0 else CERO


def ponderado_item(peso, porcentaje):
    return Decimal(peso) * Decimal(porcentaje) / CIEN


def meta_individual(objetivo_cargo, n_funcionarios):
    return Decimal(objetivo_cargo) / Decimal(max(1, n_funcionarios))


def nivel(porcentaje):
    valor = redondear(porcentaje)
    return 'verde' if valor >= 80 else 'ambar' if valor >= 60 else 'rojo'


def promedio(valores):
    valores = list(valores)
    return sum(valores, CERO) / len(valores) if valores else CERO


@dataclass(frozen=True)
class FilaCumplimiento:
    item: object
    peso: int
    meta: Decimal
    avance: int
    porcentaje: Decimal
    ponderado: Decimal

    @property
    def falta(self):
        return max(CERO, self.meta - self.avance)


def calcular_filas(metas, avances, n_funcionarios):
    """Recibe pautas y conteos ya acotados por el selector, nunca querysets."""
    filas = []
    for meta in metas:
        objetivo = meta_individual(meta.objetivo, n_funcionarios)
        avance = avances.get(meta.item_id, 0)
        porcentaje = porcentaje_item(avance, objetivo)
        filas.append(FilaCumplimiento(meta.item, meta.peso, objetivo, avance,
                                      porcentaje, ponderado_item(meta.peso, porcentaje)))
    return filas


def total_filas(filas):
    return sum((fila.ponderado for fila in filas), CERO)
