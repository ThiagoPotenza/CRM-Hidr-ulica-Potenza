"""Gerente de mesa: 2MVA Renko manda — pode flat no vermelho e reentrar."""

from __future__ import annotations

from dataclasses import dataclass

from .mva2 import DualMVASignal
from .signals import RobotSnapshot


@dataclass(frozen=True)
class DeskOrder:
    color: str  # VERMELHO | VERDE | BRANCO
    action: str  # hold | flat_reenter | flat_wait | enter
    detail: str
    aligned: bool
    pnl_points: float | None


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

    if side == "short":
        if mva == DualMVASignal.BEAR:
            return DeskOrder(
                color="VERMELHO",
                action="hold",
                detail="2MVA Renko bear alinhado ao SHORT — manter; Fib só guia alvo/stop",
                aligned=True,
                pnl_points=pnl,
            )
        if mva == DualMVASignal.BULL:
            return DeskOrder(
                color="BRANCO",
                action="flat_reenter",
                detail=(
                    "2MVA Renko bull contra o SHORT — BRANCO agora (mesmo no loss), "
                    "depois VERDE se sinal long / esperar novo pivô"
                ),
                aligned=False,
                pnl_points=pnl,
            )
        return DeskOrder(
            color="BRANCO",
            action="flat_wait",
            detail="2MVA flat/trança — sem nova ordem; se short aberto, reduz risco",
            aligned=False,
            pnl_points=pnl,
        )

    # long
    if mva == DualMVASignal.BULL:
        return DeskOrder(
            color="VERDE",
            action="hold",
            detail="2MVA Renko bull alinhado ao LONG — manter",
            aligned=True,
            pnl_points=pnl,
        )
    if mva == DualMVASignal.BEAR:
        return DeskOrder(
            color="BRANCO",
            action="flat_reenter",
            detail=(
                "2MVA Renko bear contra o LONG — BRANCO agora (mesmo no loss), "
                "depois VERMELHO se sinal short"
            ),
            aligned=False,
            pnl_points=pnl,
        )
    return DeskOrder(
        color="BRANCO",
        action="flat_wait",
        detail="2MVA flat/trança — sem nova ordem",
        aligned=False,
        pnl_points=pnl,
    )
