"""Filtro 2MVA — cruzamento de duas médias móveis sobre closes Renko."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence


class DualMVASignal(str, Enum):
    BULL = "bull"  # rápida acima da lenta
    BEAR = "bear"  # rápida abaixo da lenta
    FLAT = "flat"  # iguais / insuficiente
    CROSS_UP = "cross_up"
    CROSS_DOWN = "cross_down"


@dataclass(frozen=True)
class DualMVA:
    fast: list[float | None]
    slow: list[float | None]
    state: list[DualMVASignal]
    events: list[tuple[int, DualMVASignal]]  # só cruzamentos


def sma(values: Sequence[float], period: int) -> list[float | None]:
    if period < 1:
        raise ValueError("period deve ser >= 1")
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    window = 0.0
    for i, v in enumerate(values):
        window += v
        if i >= period:
            window -= values[i - period]
        if i >= period - 1:
            out[i] = window / period
    return out


def compute_dual_mva(
    closes: Sequence[float],
    *,
    fast_period: int = 5,
    slow_period: int = 21,
) -> DualMVA:
    """
    2MVA no Renko: evita 'trança' exigindo cruzamento confirmado
    (rápida e lenta com gap mínimo opcional tratado no scan de sinais).
    """
    if fast_period >= slow_period:
        raise ValueError("fast_period deve ser < slow_period")

    fast = sma(closes, fast_period)
    slow = sma(closes, slow_period)
    state: list[DualMVASignal] = []
    events: list[tuple[int, DualMVASignal]] = []

    prev: DualMVASignal | None = None
    for i, (f, s) in enumerate(zip(fast, slow)):
        if f is None or s is None:
            state.append(DualMVASignal.FLAT)
            continue
        if f > s:
            cur = DualMVASignal.BULL
        elif f < s:
            cur = DualMVASignal.BEAR
        else:
            cur = DualMVASignal.FLAT
        state.append(cur)
        if prev in (DualMVASignal.BEAR, DualMVASignal.FLAT) and cur == DualMVASignal.BULL:
            events.append((i, DualMVASignal.CROSS_UP))
        elif prev in (DualMVASignal.BULL, DualMVASignal.FLAT) and cur == DualMVASignal.BEAR:
            events.append((i, DualMVASignal.CROSS_DOWN))
        prev = cur if cur != DualMVASignal.FLAT else prev

    return DualMVA(fast=fast, slow=slow, state=state, events=events)
