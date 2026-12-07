"""Constrói tijolos Renko a partir de OHLC (preço de fechamento)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class RenkoBrick:
    """Um tijolo Renko confirmado."""

    index: int
    open: float
    close: float
    high: float
    low: float
    direction: int  # +1 alta, -1 baixa
    source_index: int  # índice da barra OHLC que fechou o tijolo

    @property
    def mid(self) -> float:
        return (self.open + self.close) / 2.0


def build_renko(
    closes: Sequence[float],
    brick_size: float,
    *,
    highs: Sequence[float] | None = None,
    lows: Sequence[float] | None = None,
) -> list[RenkoBrick]:
    """
    Gera Renko clássico por fechamento.

    - `brick_size` > 0
    - Cada avanço de `brick_size` no close gera um tijolo
    - Reversão exige 2× brick_size a partir do open do último tijolo
    """
    if brick_size <= 0:
        raise ValueError("brick_size deve ser > 0")
    if not closes:
        return []

    n = len(closes)
    if highs is not None and len(highs) != n:
        raise ValueError("highs deve ter o mesmo tamanho de closes")
    if lows is not None and len(lows) != n:
        raise ValueError("lows deve ter o mesmo tamanho de closes")

    bricks: list[RenkoBrick] = []
    # Âncora no primeiro close (arredonda para grade do brick)
    anchor = closes[0]
    last_close = anchor
    last_dir = 0

    for src_i, price in enumerate(closes):
        while True:
            if not bricks:
                up_level = last_close + brick_size
                down_level = last_close - brick_size
                if price >= up_level:
                    brick = _make_brick(
                        len(bricks), last_close, last_close + brick_size, 1, src_i
                    )
                    bricks.append(brick)
                    last_close = brick.close
                    last_dir = 1
                    continue
                if price <= down_level:
                    brick = _make_brick(
                        len(bricks), last_close, last_close - brick_size, -1, src_i
                    )
                    bricks.append(brick)
                    last_close = brick.close
                    last_dir = -1
                    continue
                break

            if last_dir >= 0:
                # Continuação de alta: +1 brick; reversão: -2 bricks a partir do open
                cont = last_close + brick_size
                rev = last_close - 2 * brick_size
                if price >= cont:
                    brick = _make_brick(
                        len(bricks), last_close, last_close + brick_size, 1, src_i
                    )
                    bricks.append(brick)
                    last_close = brick.close
                    last_dir = 1
                    continue
                if price <= rev:
                    # Reversão clássica: parte do OPEN do último tijolo
                    open_px = bricks[-1].open
                    brick = _make_brick(
                        len(bricks), open_px, open_px - brick_size, -1, src_i
                    )
                    bricks.append(brick)
                    last_close = brick.close
                    last_dir = -1
                    continue
                break

            # last_dir < 0 — continuação de baixa / reversão de alta
            cont = last_close - brick_size
            rev = last_close + 2 * brick_size
            if price <= cont:
                brick = _make_brick(
                    len(bricks), last_close, last_close - brick_size, -1, src_i
                )
                bricks.append(brick)
                last_close = brick.close
                last_dir = -1
                continue
            if price >= rev:
                open_px = bricks[-1].open
                brick = _make_brick(
                    len(bricks), open_px, open_px + brick_size, 1, src_i
                )
                bricks.append(brick)
                last_close = brick.close
                last_dir = 1
                continue
            break

    return bricks


def _make_brick(
    index: int, open_px: float, close_px: float, direction: int, source_index: int
) -> RenkoBrick:
    high = max(open_px, close_px)
    low = min(open_px, close_px)
    return RenkoBrick(
        index=index,
        open=open_px,
        close=close_px,
        high=high,
        low=low,
        direction=direction,
        source_index=source_index,
    )


def brick_closes(bricks: Iterable[RenkoBrick]) -> list[float]:
    return [b.close for b in bricks]
