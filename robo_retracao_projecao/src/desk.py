"""Gerente de mesa: 2MVA Renko manda — pode flat no vermelho e reentrar."""

from __future__ import annotations

from dataclasses import dataclass, field

from .colors import BRANCO, VERDE, VERMELHO
from .mva2 import DualMVASignal
from .signals import RobotSnapshot


@dataclass(frozen=True)
class RecoveryStep:
    label: str
    price: float
    pnl_if_hit: float  # vs BE; positivo = recovery / lucro


@dataclass(frozen=True)
class DeskOrder:
    color: str  # VERMELHO | VERDE | BRANCO
    action: str  # hold | flat_reenter | flat_wait | enter
    detail: str
    aligned: bool
    pnl_points: float | None
    recovery: list[RecoveryStep] = field(default_factory=list)


def advise_open_position(
    snap: RobotSnapshot,
    *,
    side: str,
    be: float | None = None,
) -> DeskOrder:
    """
    Regra: operar BTC no 2MVA Renko mesmo que precise fechar a operação.

    - short aberto + 2MVA bear → VERMELHO / hold
    - short aberto + 2MVA bull → BRANCO / flat (mesmo no loss) e segue 2MVA
    - long aberto + 2MVA bull → VERDE / hold
    - long aberto + 2MVA bear → BRANCO / flat e segue 2MVA
    """
    side = side.lower().strip()
    if side not in ("long", "short"):
        raise ValueError("side deve ser long ou short")

    mva = snap.mva.state[-1] if snap.mva.state else DualMVASignal.FLAT
    last = snap.last_price
    pnl = None
    if be is not None:
        pnl = (last - be) if side == "long" else (be - last)

    recovery = _recovery_ladder(snap, side=side, be=be)

    if side == "short":
        if mva == DualMVASignal.BEAR:
            detail = (
                "2MVA Renko bear alinhado ao SHORT — manter para recuperar o loss; "
                "Fib guia a escada até BE e alvos"
            )
            return DeskOrder(
                color=VERMELHO,
                action="hold",
                detail=detail,
                aligned=True,
                pnl_points=pnl,
                recovery=recovery,
            )
        if mva == DualMVASignal.BULL:
            return DeskOrder(
                color=BRANCO,
                action="flat_reenter",
                detail=(
                    "2MVA Renko bull contra o SHORT — BRANCO agora (mesmo no loss), "
                    "depois reentra alinhado para recuperar"
                ),
                aligned=False,
                pnl_points=pnl,
                recovery=recovery,
            )
        return DeskOrder(
            color=BRANCO,
            action="flat_wait",
            detail="2MVA flat/trança — sem nova ordem; se short aberto, reduz risco",
            aligned=False,
            pnl_points=pnl,
            recovery=recovery,
        )

    # long
    if mva == DualMVASignal.BULL:
        return DeskOrder(
            color=VERDE,
            action="hold",
            detail="2MVA Renko bull alinhado ao LONG — manter para recuperar o loss",
            aligned=True,
            pnl_points=pnl,
            recovery=recovery,
        )
    if mva == DualMVASignal.BEAR:
        return DeskOrder(
            color=BRANCO,
            action="flat_reenter",
            detail=(
                "2MVA Renko bear contra o LONG — BRANCO agora (mesmo no loss), "
                "depois VERMELHO se sinal short para recuperar"
            ),
            aligned=False,
            pnl_points=pnl,
            recovery=recovery,
        )
    return DeskOrder(
        color=BRANCO,
        action="flat_wait",
        detail="2MVA flat/trança — sem nova ordem",
        aligned=False,
        pnl_points=pnl,
        recovery=recovery,
    )


def _recovery_ladder(
    snap: RobotSnapshot,
    *,
    side: str,
    be: float | None,
) -> list[RecoveryStep]:
    """Escada de preços para zerar o loss e seguir nos alvos Fib."""
    if be is None:
        return []

    steps: list[RecoveryStep] = []

    def pnl_at(price: float) -> float:
        return (price - be) if side == "long" else (be - price)

    # Degraus do impulso / retração relevantes
    if snap.impulse and snap.retracement:
        _a, b = snap.impulse
        steps.append(
            RecoveryStep(label="fundo/topo do impulso (B)", price=b.price, pnl_if_hit=pnl_at(b.price))
        )
        for key, label in (("0.382", "retr 38.2"), ("0.0", "retr 0% / B")):
            if key in snap.retracement.levels:
                px = snap.retracement.levels[key]
                steps.append(RecoveryStep(label=label, price=px, pnl_if_hit=pnl_at(px)))

    steps.append(RecoveryStep(label="BE (zerar loss)", price=be, pnl_if_hit=0.0))

    if snap.projection:
        for key, label in (
            ("0.618", "alvo 1 · 61.8%"),
            ("1.0", "alvo 2 · 100%"),
            ("1.618", "alvo 3 · 161.8%"),
        ):
            if key in snap.projection.levels:
                px = snap.projection.levels[key]
                steps.append(
                    RecoveryStep(label=label, price=px, pnl_if_hit=pnl_at(px))
                )

    # Ordena na direção da recuperação
    reverse = side == "short"
    # unique by rounded price
    seen: set[float] = set()
    ordered: list[RecoveryStep] = []
    for step in sorted(steps, key=lambda s: s.price, reverse=reverse):
        key = round(step.price, 1)
        if key in seen:
            continue
        seen.add(key)
        ordered.append(step)
    return ordered
