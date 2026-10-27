"""Aritmética pura de la agenda validada; no consulta ni modifica modelos.

El cumplimiento es **del funcionario** (Guía del proyecto: RF-022 cuenta el avance «por ítem, funcionario, delegación y
período»; RF-024, «total ponderado personal»). La meta que se guarda por cargo y delegación es la del cargo completo: la
meta individual es el objetivo del cargo dividido entre su personal activo. El porcentaje de cada ítem se topa en 100 %
antes de ponderar, y los agregados (cargo, delegación) son el promedio de los totales individuales.
`calcular_filas(metas, avances)` sin `n_funcionarios` calcula el cargo completo (pantalla Metas).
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
    """Meta de una persona: el objetivo del cargo entre su personal activo (mínimo una persona)."""
    return Decimal(objetivo_cargo) / Decimal(max(1, n_funcionarios))


def cumplimiento_item(peso, objetivo, avance):
    """LA fórmula del sistema, en un solo lugar. Devuelve (porcentaje, aporte al total).

    porcentaje = avance / objetivo × 100, con tope de 100.
    aporte     = peso × porcentaje / 100.
    Ejemplo: peso 25, objetivo 4, avance 1 → 25 %, aporte 6,25.
    Si cambia la regla (otro tope, otro redondeo), se cambia solo aquí.
    """
    porcentaje = porcentaje_item(avance, objetivo)
    return porcentaje, ponderado_item(peso, porcentaje)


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


def calcular_filas(metas, avances, n_funcionarios=1):
    """Recibe pautas y conteos ya acotados por el selector, nunca querysets."""
    filas = []
    for meta in metas:
        objetivo = meta_individual(meta.objetivo, n_funcionarios)
        avance = avances.get(meta.item_id, 0)
        porcentaje, aporte = cumplimiento_item(meta.peso, objetivo, avance)
        filas.append(FilaCumplimiento(meta.item, meta.peso, objetivo, avance, porcentaje, aporte))
    return filas


def total_filas(filas):
    return sum((fila.ponderado for fila in filas), CERO)
