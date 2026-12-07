"""Retração e projeção Fibonacci (metodologia estilo Projeto Os 10%)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


# Níveis clássicos de retração + 0/100
RETRACEMENT_RATIOS: tuple[float, ...] = (0.0, 0.382, 0.5, 0.618, 1.0)

# Alvos de projeção após acionar o pivô (Os 10% / projeção da perna)
PROJECTION_RATIOS: tuple[float, ...] = (0.618, 1.0, 1.272, 1.618)


@dataclass(frozen=True)
class FibLevels:
    """Níveis de preço derivados de um movimento A→B."""

    start: float  # A
    end: float  # B
    direction: int  # +1 impulso de alta (A < B), -1 impulso de baixa (A > B)
    levels: Mapping[str, float]

    def price_at(self, ratio: float) -> float:
        key = _ratio_key(ratio)
        if key not in self.levels:
            raise KeyError(f"razão {ratio} não está em levels")
        return self.levels[key]


def compute_retracement(start: float, end: float) -> FibLevels:
    """
    Retração do movimento A→B.

    Em alta (A < B): 0% = B (topo), 100% = A (fundo) — preço corrige DE VOLTA para A.
    Em baixa (A > B): 0% = B (fundo), 100% = A (topo).

    Isso espelha a ferramenta de retração: medir quanto do impulso foi devolvido.
    """
    direction = 1 if end >= start else -1
    span = end - start
    levels: dict[str, float] = {}
    for r in RETRACEMENT_RATIOS:
        # 0% no fim do impulso (end), 100% no início (start)
        price = end - span * r
        levels[_ratio_key(r)] = price
    return FibLevels(start=start, end=end, direction=direction, levels=levels)


def compute_projection(
    start: float,
    end: float,
    *,
    from_price: float | None = None,
) -> FibLevels:
    """
    Projeção (extensão) da perna A→B a partir de `from_price` (default = end).

    Alvos: 61.8%, 100%, 127.2%, 161.8% do tamanho |B−A| na direção do impulso.
    Útil depois que o pivô é acionado e a 1ª retração já foi testada.
    """
    direction = 1 if end >= start else -1
    span = abs(end - start)
    anchor = end if from_price is None else from_price
    levels: dict[str, float] = {}
    for r in PROJECTION_RATIOS:
        price = anchor + direction * span * r
        levels[_ratio_key(r)] = price
    return FibLevels(start=start, end=end, direction=direction, levels=levels)


def _ratio_key(ratio: float) -> str:
    # Normaliza chaves estáveis: "0.618", "1.0", "1.272"
    text = f"{ratio:.3f}".rstrip("0").rstrip(".")
    if text == "1":
        return "1.0"
    if text == "0":
        return "0.0"
    return text
