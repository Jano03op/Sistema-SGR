"""
Reglas de cálculo del cumplimiento (parte pura + consultas).

  * Avance del funcionario por ítem = actividades con evidencia aprobada de ese ítem
    dentro del período (contrato Actividad.aprobadas_de).
  * Meta individual = objetivo del cargo ÷ funcionarios activos del cargo en la delegación.
  * % del ítem = min(100, avance ÷ meta × 100); si la meta es 0, el resultado es 0.
  * Ponderado = peso × % ÷ 100;  Total = suma de ponderados.
  * Delegación = promedio simple del total de sus funcionarios activos.
  * Semáforo: verde ≥ umbral de referencia (80), ámbar ≥ 60, rojo en otro caso;
    se evalúa con el porcentaje redondeado a entero, el mismo que se muestra.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count

from cuentas.validadores import Rol

CIEN = Decimal("100")
CERO = Decimal("0")


# ------------------------------------------------------------ funciones puras
def redondear(valor):
    return int(Decimal(valor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def porcentaje_item(avance, meta):
    meta = Decimal(meta)
    if meta <= 0:
        return CERO
    return min(CIEN, (Decimal(avance) / meta) * CIEN)


def ponderado_item(peso, porcentaje):
    return Decimal(peso) * Decimal(porcentaje) / CIEN


def meta_individual(objetivo_cargo, n_funcionarios):
    return Decimal(objetivo_cargo) / Decimal(max(1, int(n_funcionarios)))


def nivel(porcentaje, verde=80, ambar=60):
    p = redondear(porcentaje)
    if p >= verde:
        return "verde"
    if p >= ambar:
        return "ambar"
    return "rojo"


def promedio(valores):
    valores = list(valores)
    if not valores:
        return CERO
    return sum(valores, CERO) / Decimal(len(valores))


def umbrales():
    from .models import ParametroSistema

    return ParametroSistema.entero("umbral_referencia", 80), ParametroSistema.entero("umbral_ambar", 60)


# ---------------------------------------------------------------- resultados
@dataclass
class FilaCumplimiento:
    item: object
    peso: Decimal
    meta: Decimal
    avance: int
    porcentaje: Decimal
    ponderado: Decimal

    @property
    def porcentaje_entero(self):
        return redondear(self.porcentaje)

    @property
    def falta(self):
        return max(Decimal(0), self.meta - Decimal(self.avance))


@dataclass
class ResultadoFuncionario:
    funcionario: object
    filas: list = field(default_factory=list)
    total: Decimal = CERO

    @property
    def total_entero(self):
        return redondear(self.total)

    @property
    def suma_pesos(self):
        return sum((f.peso for f in self.filas), CERO)


@dataclass
class ResultadoCargo:
    delegacion: object
    cargo: object
    filas: list = field(default_factory=list)
    total: Decimal = CERO
    n_funcionarios: int = 0

    @property
    def total_entero(self):
        return redondear(self.total)

    @property
    def suma_pesos(self):
        return sum((f.peso for f in self.filas), CERO)


# ------------------------------------------------------------------ consultas
def periodo_abierto():
    from indicadores.models import Periodo

    return Periodo.objects.filter(abierto=True).first()


def funcionarios_activos(delegacion, cargo=None):
    qs = (
        get_user_model().objects.filter(rol=Rol.FUNCIONARIO, is_active=True, delegacion=delegacion)
        .select_related("cargo").order_by("first_name", "last_name", "id")
    )
    if cargo is not None:
        qs = qs.filter(cargo=cargo)
    return qs


def _avances(ids, periodo):
    """Actividades con evidencia aprobada dentro del período, por (funcionario, ítem).

    Es la misma regla de Actividad.aprobadas_de(funcionario, item, periodo), agrupada
    en una sola consulta; las desactivadas desde la agenda no cuentan.
    """
    from actividades.models import Actividad, Evidencia

    filas = (
        Actividad.objects.filter(
            funcionario_id__in=list(ids),
            fecha__gte=periodo.fecha_inicio, fecha__lte=periodo.fecha_fin,
            evidencia__estado=Evidencia.Estado.APROBADA,
        )
        .exclude(datos_agenda__desactivada=True)
        .values("funcionario_id", "item_id").annotate(n=Count("id"))
    )
    return {(f["funcionario_id"], f["item_id"]): f["n"] for f in filas}


def pauta_de(delegacion, periodo, cargo=None):
    """Metas vigentes agrupadas por cargo: {cargo_id: [MetaItem]}."""
    from indicadores.models import MetaItem

    qs = MetaItem.objects.filter(
        periodo=periodo, item__delegacion=delegacion, item__activo=True
    ).select_related("item")
    if cargo is not None:
        qs = qs.filter(item__cargo=cargo)
    agrupadas = defaultdict(list)
    for meta in qs.order_by("item_id"):
        agrupadas[meta.item.cargo_id].append(meta)
    return agrupadas


def calcular_delegacion(delegacion, periodo, cargo=None):
    """Cumplimiento de cada funcionario: {cargo_id: [ResultadoFuncionario]}."""
    if periodo is None:
        return {}
    personal = list(funcionarios_activos(delegacion, cargo))
    por_cargo = Counter(u.cargo_id for u in personal)
    pautas = pauta_de(delegacion, periodo, cargo)
    avances = _avances([u.id for u in personal], periodo)

    resultado = defaultdict(list)
    for u in personal:
        filas = []
        for meta in pautas.get(u.cargo_id, []):
            objetivo = meta_individual(meta.objetivo, por_cargo[u.cargo_id])
            avance = avances.get((u.id, meta.item_id), 0)
            pct = porcentaje_item(avance, objetivo)
            filas.append(FilaCumplimiento(meta.item, Decimal(meta.peso), objetivo, avance, pct, ponderado_item(meta.peso, pct)))
        total = sum((f.ponderado for f in filas), CERO)
        resultado[u.cargo_id].append(ResultadoFuncionario(u, filas, total))
    return dict(resultado)


def calcular_funcionario(usuario, periodo):
    if periodo is None or usuario.delegacion_id is None or usuario.cargo_id is None:
        return ResultadoFuncionario(usuario)
    for r in calcular_delegacion(usuario.delegacion, periodo, usuario.cargo).get(usuario.cargo_id, []):
        if r.funcionario.id == usuario.id:
            return r
    return ResultadoFuncionario(usuario)


def calcular_cargo(delegacion, cargo, periodo):
    """Cumplimiento a nivel de pauta: el avance es la suma de todo el cargo."""
    resultado = ResultadoCargo(delegacion, cargo)
    if periodo is None:
        return resultado
    personal = list(funcionarios_activos(delegacion, cargo))
    resultado.n_funcionarios = len(personal)
    avances = _avances([u.id for u in personal], periodo)
    for meta in pauta_de(delegacion, periodo, cargo).get(cargo.id, []):
        avance = sum(avances.get((u.id, meta.item_id), 0) for u in personal)
        pct = porcentaje_item(avance, meta.objetivo)
        resultado.filas.append(
            FilaCumplimiento(meta.item, Decimal(meta.peso), Decimal(meta.objetivo), avance, pct, ponderado_item(meta.peso, pct))
        )
    resultado.total = sum((f.ponderado for f in resultado.filas), CERO)
    return resultado


def total_delegacion(resultados_por_cargo):
    totales = [r.total for lista in resultados_por_cargo.values() for r in lista]
    return promedio(totales)


def snapshot_pauta(delegacion, cargo, periodo):
    """Pauta en forma comparable y serializable (para el compromiso trimestral)."""
    if periodo is None or delegacion is None or cargo is None:
        return []
    return [
        {"item": m.item.nombre, "peso": m.peso, "objetivo": m.objetivo}
        for m in pauta_de(delegacion, periodo, cargo).get(cargo.id, [])
    ]
