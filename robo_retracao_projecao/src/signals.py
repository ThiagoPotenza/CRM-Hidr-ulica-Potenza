"""Robô: pivô Renko → retração → projeção + filtro 2MVA."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from .colors import VERDE, VERMELHO
from .fibonacci import FibLevels, compute_projection, compute_retracement
from .mva2 import DualMVA, DualMVASignal, compute_dual_mva
from .pivots import Pivot, PivotKind, detect_pivots, last_impulse
from .renko import RenkoBrick, build_renko


@dataclass(frozen=True)
class RobotSignal:
    side: str  # "long" | "short"
    reason: str
    pivot_a: Pivot
    pivot_b: Pivot
    retracement: FibLevels
    projection: FibLevels
    entry_zone: tuple[float, float]  # (38.2, 61.8) da retração
    mva_state: DualMVASignal
    last_price: float
    brick_index: int
    color: str = VERMELHO  # VERMELHO vende | VERDE compra
    extras: dict = field(default_factory=dict)


@dataclass(frozen=True)
class RobotSnapshot:
    bricks: list[RenkoBrick]
    pivots: list[Pivot]
    mva: DualMVA
    impulse: tuple[Pivot, Pivot] | None
    retracement: FibLevels | None
    projection: FibLevels | None
    signals: list[RobotSignal]
    last_price: float
    brick_size: float


def scan_signals(
    closes: Sequence[float],
    *,
    brick_size: float,
    pivot_left: int = 2,
    pivot_right: int = 2,
    fast_period: int = 5,
    slow_period: int = 21,
    require_mva_align: bool = True,
) -> RobotSnapshot:
    """
    Pipeline Os 10% adaptado a Renko:

    1. Converte closes → tijolos Renko
    2. Detecta pivôs objetivos
    3. Último impulso A→B → retração 38.2 / 50 / 61.8
    4. Projeta alvos 61.8 / 100 / 127.2 / 161.8
    5. Sinal de pullback na zona 38.2–61.8 alinhado ao 2MVA

    Precedência: pullback na zona bloqueia pivô oposto no mesmo snapshot.
    Setups de rompimento sem alvo rentável restante são invalidados.
    """
    bricks = build_renko(closes, brick_size)
    if not bricks:
        return RobotSnapshot(
            bricks=[],
            pivots=[],
            mva=DualMVA(fast=[], slow=[], state=[], events=[]),
            impulse=None,
            retracement=None,
            projection=None,
            signals=[],
            last_price=float(closes[-1]) if closes else 0.0,
            brick_size=brick_size,
        )

    brick_closes = [b.close for b in bricks]
    pivots = detect_pivots(bricks, left=pivot_left, right=pivot_right)
    mva = compute_dual_mva(
        brick_closes, fast_period=fast_period, slow_period=slow_period
    )
    impulse = last_impulse(pivots)
    last_price = float(closes[-1])
    last_brick_i = bricks[-1].index

    retracement = None
    projection = None
    signals: list[RobotSignal] = []

    if impulse is not None:
        a, b = impulse
        retracement = compute_retracement(a.price, b.price)
        projection = compute_projection(a.price, b.price)

        z38 = retracement.levels["0.382"]
        z618 = retracement.levels["0.618"]
        entry_lo, entry_hi = (min(z38, z618), max(z38, z618))

        mva_state = (
            mva.state[last_brick_i]
            if last_brick_i < len(mva.state)
            else DualMVASignal.FLAT
        )

        if a.kind == PivotKind.LOW and b.kind == PivotKind.HIGH:
            signals.extend(
                _signals_from_bull_impulse(
                    a=a,
                    b=b,
                    retracement=retracement,
                    projection=projection,
                    entry_lo=entry_lo,
                    entry_hi=entry_hi,
                    last_price=last_price,
                    last_brick=bricks[-1],
                    mva_state=mva_state,
                    require_mva_align=require_mva_align,
                )
            )
        elif a.kind == PivotKind.HIGH and b.kind == PivotKind.LOW:
            signals.extend(
                _signals_from_bear_impulse(
                    a=a,
                    b=b,
                    retracement=retracement,
                    projection=projection,
                    entry_lo=entry_lo,
                    entry_hi=entry_hi,
                    last_price=last_price,
                    last_brick=bricks[-1],
                    mva_state=mva_state,
                    require_mva_align=require_mva_align,
                )
            )

    return RobotSnapshot(
        bricks=bricks,
        pivots=pivots,
        mva=mva,
        impulse=impulse,
        retracement=retracement,
        projection=projection,
        signals=signals,
        last_price=last_price,
        brick_size=brick_size,
    )


def _bear_projection_from_broken_high(a: Pivot, b: Pivot) -> FibLevels:
    """Pivô de baixa acionado: topo B rompido; alvos = extensão da perna A→B para baixo."""
    span = abs(b.price - a.price)
    return FibLevels(
        start=a.price,
        end=b.price,
        direction=-1,
        levels={
            "0.618": b.price - span * 0.618,
            "1.0": b.price - span * 1.0,
            "1.272": b.price - span * 1.272,
            "1.618": b.price - span * 1.618,
        },
    )


def _bull_projection_from_broken_low(a: Pivot, b: Pivot) -> FibLevels:
    span = abs(b.price - a.price)
    return FibLevels(
        start=a.price,
        end=b.price,
        direction=1,
        levels={
            "0.618": b.price + span * 0.618,
            "1.0": b.price + span * 1.0,
            "1.272": b.price + span * 1.272,
            "1.618": b.price + span * 1.618,
        },
    )


def _profitable_targets(
    *,
    side: str,
    last_price: float,
    levels: dict[str, float],
) -> dict[str, float] | None:
    """
    Mantém só alvos do lado lucrativo do preço atual.
    Short: alvo < last; long: alvo > last.
    Invalida o setup se o 1º alvo (0.618) já foi ultrapassado.
    """
    first = levels.get("0.618")
    if first is None:
        return None
    if side == "short" and last_price <= first:
        return None
    if side == "long" and last_price >= first:
        return None

    kept: dict[str, float] = {}
    for key in ("0.618", "1.0", "1.272", "1.618"):
        if key not in levels:
            continue
        px = levels[key]
        if side == "short" and px < last_price:
            kept[key] = px
        elif side == "long" and px > last_price:
            kept[key] = px
    if "0.618" not in kept:
        return None
    return kept


def _target_extras(kept: dict[str, float], **extra: object) -> dict:
    out: dict = {}
    mapping = [("0.618", "alvo_1"), ("1.0", "alvo_2"), ("1.618", "alvo_3")]
    for src, dst in mapping:
        if src in kept:
            out[dst] = kept[src]
    out.update(extra)
    return out


def _signals_from_bull_impulse(
    *,
    a: Pivot,
    b: Pivot,
    retracement: FibLevels,
    projection: FibLevels,
    entry_lo: float,
    entry_hi: float,
    last_price: float,
    last_brick: RenkoBrick,
    mva_state: DualMVASignal,
    require_mva_align: bool,
) -> list[RobotSignal]:
    out: list[RobotSignal] = []
    in_zone = entry_lo <= last_price <= entry_hi
    aligned_long = mva_state == DualMVASignal.BULL
    aligned_short = mva_state == DualMVASignal.BEAR

    # Precedência: pullback na zona impede pivô oposto no mesmo snapshot
    if in_zone and (aligned_long or not require_mva_align):
        kept = _profitable_targets(
            side="long", last_price=last_price, levels=dict(projection.levels)
        )
        if kept is not None:
            out.append(
                RobotSignal(
                    side="long",
                    reason="pullback_retracao_alta",
                    pivot_a=a,
                    pivot_b=b,
                    retracement=retracement,
                    projection=projection,
                    entry_zone=(entry_lo, entry_hi),
                    mva_state=mva_state,
                    last_price=last_price,
                    brick_index=last_brick.index,
                    color=VERDE,
                    extras=_target_extras(kept),
                )
            )
        return out

    # Rompimento de baixa: só abaixo da zona (não conflita com pullback)
    if last_price < entry_lo and last_brick.direction < 0:
        if aligned_short or not require_mva_align:
            bear_proj = _bear_projection_from_broken_high(a, b)
            kept = _profitable_targets(
                side="short", last_price=last_price, levels=dict(bear_proj.levels)
            )
            if kept is not None:
                out.append(
                    RobotSignal(
                        side="short",
                        reason="pivot_baixa_acionado",
                        pivot_a=a,
                        pivot_b=b,
                        retracement=retracement,
                        projection=bear_proj,
                        entry_zone=(entry_lo, entry_hi),
                        mva_state=mva_state,
                        last_price=last_price,
                        brick_index=last_brick.index,
                        color=VERMELHO,
                        extras=_target_extras(
                            kept,
                            nota="1º alvo = 61.8% da perna; sombra pode ser pullback nele",
                        ),
                    )
                )
    return out


def _signals_from_bear_impulse(
    *,
    a: Pivot,
    b: Pivot,
    retracement: FibLevels,
    projection: FibLevels,
    entry_lo: float,
    entry_hi: float,
    last_price: float,
    last_brick: RenkoBrick,
    mva_state: DualMVASignal,
    require_mva_align: bool,
) -> list[RobotSignal]:
    out: list[RobotSignal] = []
    in_zone = entry_lo <= last_price <= entry_hi
    aligned_short = mva_state == DualMVASignal.BEAR
    aligned_long = mva_state == DualMVASignal.BULL

    if in_zone and (aligned_short or not require_mva_align):
        kept = _profitable_targets(
            side="short", last_price=last_price, levels=dict(projection.levels)
        )
        if kept is not None:
            out.append(
                RobotSignal(
                    side="short",
                    reason="pullback_retracao_baixa",
                    pivot_a=a,
                    pivot_b=b,
                    retracement=retracement,
                    projection=projection,
                    entry_zone=(entry_lo, entry_hi),
                    mva_state=mva_state,
                    last_price=last_price,
                    brick_index=last_brick.index,
                    color=VERMELHO,
                    extras=_target_extras(kept),
                )
            )
        return out

    if last_price > entry_hi and last_brick.direction > 0:
        if aligned_long or not require_mva_align:
            bull_proj = _bull_projection_from_broken_low(a, b)
            kept = _profitable_targets(
                side="long", last_price=last_price, levels=dict(bull_proj.levels)
            )
            if kept is not None:
                out.append(
                    RobotSignal(
                        side="long",
                        reason="pivot_alta_acionado",
                        pivot_a=a,
                        pivot_b=b,
                        retracement=retracement,
                        projection=bull_proj,
                        entry_zone=(entry_lo, entry_hi),
                        mva_state=mva_state,
                        last_price=last_price,
                        brick_index=last_brick.index,
                        color=VERDE,
                        extras=_target_extras(kept),
                    )
                )
    return out
