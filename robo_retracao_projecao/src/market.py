"""Fonte de preços (Yahoo Finance) — Binance bloqueada em alguns ambientes."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


def fetch_yahoo_ohlc(
    symbol: str = "BTC-USD",
    *,
    interval: str = "5m",
    range_: str = "5d",
) -> list[Candle]:
    """
    Baixa OHLC do Yahoo Chart API.

    interval: 1m, 5m, 15m, 1h, 1d…
    range_: 1d, 5d, 1mo, 3mo…
    """
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{symbol}?interval={interval}&range={range_}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode())

    result = payload["chart"]["result"][0]
    ts_list = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    candles: list[Candle] = []
    for i, ts in enumerate(ts_list):
        o, h, l, c, v = (
            quote["open"][i],
            quote["high"][i],
            quote["low"][i],
            quote["close"][i],
            quote["volume"][i],
        )
        if None in (o, h, l, c):
            continue
        candles.append(
            Candle(
                ts=int(ts),
                open=float(o),
                high=float(h),
                low=float(l),
                close=float(c),
                volume=float(v or 0.0),
            )
        )
    return candles


def fetch_spot_usd() -> float:
    """Spot BTC via Coinbase (fallback rápido)."""
    url = "https://api.coinbase.com/v2/prices/BTC-USD/spot"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
    return float(data["data"]["amount"])
