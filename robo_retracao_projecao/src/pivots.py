"""Detecção objetiva de pivôs em série Renko (sem subjetividade de tempo)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from .renko import RenkoBrick


class PivotKind(str, Enum):
    HIGH = "high"
    LOW = "low"


@dataclass(frozen=True)
class Pivot:
    kind: PivotKind
    index: int
    price: float
    brick: RenkoBrick


def detect_pivots(
    bricks: Sequence[RenkoBrick],
    *,
    left: int = 2,
    right: int = 2,
) -> list[Pivot]:
    """
    Pivô de alta/baixa confirmado com `left` tijolos à esquerda e `right` à direita.

    Em Renko, o close do tijolo é o preço do pivô (high para topo, low para fundo).
    """
    if left < 1 or right < 1:
        raise ValueError("left e right devem ser >= 1")
    if len(bricks) < left + right + 1:
        return []

    pivots: list[Pivot] = []
    closes = [b.close for b in bricks]

    for i in range(left, len(bricks) - right):
        window_left = closes[i - left : i]
        window_right = closes[i + 1 : i + 1 + right]
        c = closes[i]

        is_high = all(c > x for x in window_left) and all(c >= x for x in window_right)
        is_low = all(c < x for x in window_left) and all(c <= x for x in window_right)

        if is_high and not is_low:
            pivots.append(
                Pivot(kind=PivotKind.HIGH, index=i, price=c, brick=bricks[i])
            )
        elif is_low and not is_high:
            pivots.append(
                Pivot(kind=PivotKind.LOW, index=i, price=c, brick=bricks[i])
            )

    return pivots


def last_impulse(
    pivots: Sequence[Pivot],
) -> tuple[Pivot, Pivot] | None:
    """
    Último impulso A→B: dois pivôs consecutivos de tipos opostos.
    Preferimos o par mais recente com HIGH→LOW (baixa) ou LOW→HIGH (alta).
    """
    if len(pivots) < 2:
        return None
    for j in range(len(pivots) - 1, 0, -1):
        a, b = pivots[j - 1], pivots[j]
        if a.kind != b.kind and a.index < b.index:
            return a, b
    return None
