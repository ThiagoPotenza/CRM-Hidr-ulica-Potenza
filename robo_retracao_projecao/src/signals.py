"""Robô: pivô Renko → retração → projeção + filtro 2MVA."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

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
    aligned = mva_state == DualMVASignal.BULL
    if in_zone and (aligned or not require_mva_align):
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
                extras={
                    "alvo_1": projection.levels["0.618"],
                    "alvo_2": projection.levels["1.0"],
                    "alvo_3": projection.levels["1.618"],
                },
            )
        )

    if last_price < b.price and last_brick.direction < 0:
        if mva_state == DualMVASignal.BEAR or not require_mva_align:
            bear_proj = _bear_projection_from_broken_high(a, b)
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
                    extras={
                        "alvo_1": bear_proj.levels["0.618"],
                        "alvo_2": bear_proj.levels["1.0"],
                        "alvo_3": bear_proj.levels["1.618"],
                        "nota": "1º alvo = 61.8% da perna; sombra pode ser pullback nele",
                    },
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
    aligned = mva_state == DualMVASignal.BEAR
    if in_zone and (aligned or not require_mva_align):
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
                extras={
                    "alvo_1": projection.levels["0.618"],
                    "alvo_2": projection.levels["1.0"],
                    "alvo_3": projection.levels["1.618"],
                },
            )
        )

    if last_price > b.price and last_brick.direction > 0:
        if mva_state == DualMVASignal.BULL or not require_mva_align:
            bull_proj = _bull_projection_from_broken_low(a, b)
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
                    extras={
                        "alvo_1": bull_proj.levels["0.618"],
                        "alvo_2": bull_proj.levels["1.0"],
                        "alvo_3": bull_proj.levels["1.618"],
                    },
                )
            )
    return out
