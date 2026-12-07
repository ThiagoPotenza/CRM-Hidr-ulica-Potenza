"""Cores da mesa Nébula — acompanhamento operacional."""

from __future__ import annotations

# Contrato fixo da mesa
VERMELHO = "VERMELHO"  # vende / short
VERDE = "VERDE"  # compra / long
BRANCO = "BRANCO"  # encerra operação


def color_for_side(side: str) -> str:
    s = side.lower().strip()
    if s == "short":
        return VERMELHO
    if s == "long":
        return VERDE
    return BRANCO


def color_legend() -> str:
    return f"{VERMELHO}=vende | {VERDE}=compra | {BRANCO}=encerra operação"
