#!/usr/bin/env python3
"""CLI do robô de retração/projeção em Renko + 2MVA."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Permite `python -m` a partir da pasta do pacote ou da raiz do repo
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.colors import BRANCO, VERDE, VERMELHO, color_legend  # noqa: E402
from src.desk import advise_open_position  # noqa: E402
from src.market import fetch_spot_usd, fetch_yahoo_ohlc  # noqa: E402
from src.signals import scan_signals  # noqa: E402


def _fmt(x: float) -> str:
    if abs(x) >= 1000:
        return f"{x:,.1f}"
    return f"{x:.4f}"


def run(args: argparse.Namespace) -> int:
    candles = fetch_yahoo_ohlc(
        args.symbol, interval=args.interval, range_=args.range
    )
    if len(candles) < 20:
        print("Poucos candles — tente ampliar --range", file=sys.stderr)
        return 1

    closes = [c.close for c in candles]
    spot = None
    try:
        # Spot Coinbase é BTC-USD — não misturar com BTC-EUR/BRL
        if args.symbol.upper().replace("_", "-") == "BTC-USD":
            spot = fetch_spot_usd()
    except Exception:
        spot = None

    # Acrescenta spot como nova observação (não substitui o último close válido)
    closes_for_scan = list(closes)
    if spot is not None:
        closes_for_scan.append(spot)
    last = closes_for_scan[-1]

    snap = scan_signals(
        closes_for_scan,
        brick_size=args.brick,
        pivot_left=args.pivot_left,
        pivot_right=args.pivot_right,
        fast_period=args.fast,
        slow_period=args.slow,
        require_mva_align=not args.no_mva_filter,
    )

    report = {
        "symbol": args.symbol,
        "interval_fonte": args.interval,
        "nota": "Fonte em tempo gera Renko; operação é em tijolos, não em minuto.",
        "brick_size": args.brick,
        "candles": len(candles),
        "bricks": len(snap.bricks),
        "last_price": snap.last_price,
        "spot": spot,
        "pivots": [
            {"kind": p.kind.value, "index": p.index, "price": p.price}
            for p in snap.pivots[-8:]
        ],
        "impulse": None,
        "retracement": None,
        "projection": None,
        "mva_state": snap.mva.state[-1].value if snap.mva.state else None,
        "signals": [],
    }

    if snap.impulse:
        a, b = snap.impulse
        report["impulse"] = {
            "a": {"kind": a.kind.value, "price": a.price, "index": a.index},
            "b": {"kind": b.kind.value, "price": b.price, "index": b.index},
        }
    if snap.retracement:
        report["retracement"] = dict(snap.retracement.levels)
    if snap.projection:
        report["projection"] = dict(snap.projection.levels)

    report["cores"] = {
        "VERMELHO": "vende",
        "VERDE": "compra",
        "BRANCO": "encerra operação",
    }
    for s in snap.signals:
        report["signals"].append(
            {
                "color": s.color,
                "side": s.side,
                "reason": s.reason,
                "entry_zone": list(s.entry_zone),
                "mva": s.mva_state.value,
                "last_price": s.last_price,
                "extras": s.extras,
            }
        )

    desk = None
    if args.side:
        desk = advise_open_position(snap, side=args.side, be=args.be)
        report["desk"] = {
            "open_side": args.side,
            "be": args.be,
            "color": desk.color,
            "action": desk.action,
            "detail": desk.detail,
            "aligned": desk.aligned,
            "pnl_points": desk.pnl_points,
            "recovery": [
                {
                    "label": s.label,
                    "price": s.price,
                    "pnl_if_hit": s.pnl_if_hit,
                }
                for s in desk.recovery
            ],
        }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"=== Robô retração/projeção · Renko + 2MVA · {args.symbol} ===")
    print(f"Fonte OHLC: {args.interval} / {args.range}  →  tijolo={args.brick}")
    print(f"Candles={len(candles)}  Bricks={len(snap.bricks)}  Last={_fmt(last)}")
    if snap.mva.state:
        print(f"2MVA: {snap.mva.state[-1].value} (fast={args.fast} slow={args.slow})")
    if snap.impulse:
        a, b = snap.impulse
        print(
            f"Impulso: {a.kind.value}@{_fmt(a.price)} → {b.kind.value}@{_fmt(b.price)}"
        )
    if snap.retracement:
        print("Retração:")
        for k in ("0.0", "0.382", "0.5", "0.618", "1.0"):
            if k in snap.retracement.levels:
                print(f"  {k:>6}: {_fmt(snap.retracement.levels[k])}")
    if snap.projection:
        print("Projeção (alvos):")
        for k in ("0.618", "1.0", "1.272", "1.618"):
            if k in snap.projection.levels:
                print(f"  {k:>6}: {_fmt(snap.projection.levels[k])}")
    print(f"ACOMPANHAMENTO CORES: {color_legend()}")
    if desk is not None:
        print("--- Ordem Nébula (2MVA Renko manda) ---")
        print(f"  Posição aberta: {args.side.upper()}  BE={args.be}")
        if desk.pnl_points is not None:
            print(f"  PnL pts (approx): {_fmt(desk.pnl_points)}")
        print(f"  COR={desk.color}  action={desk.action}")
        if desk.color == BRANCO:
            print("  → ENCERRAR operação agora")
        elif desk.color == VERMELHO:
            print("  → VENDER / manter short")
        elif desk.color == VERDE:
            print("  → COMPRAR / manter long")
        print(f"  {desk.detail}")
        if desk.recovery:
            print("  Escada para recuperar o loss:")
            for step in desk.recovery:
                mark = ""
                if args.be is not None and abs(step.price - args.be) < 1e-6:
                    mark = " ← zerar"
                elif step.pnl_if_hit > 0:
                    mark = " ← lucro"
                print(
                    f"    {step.label:<28} {_fmt(step.price)}"
                    f"  pnl≈{_fmt(step.pnl_if_hit)}{mark}"
                )
    if not snap.signals:
        print(f"Sinais: nenhum → {BRANCO} (sem nova entrada / só gerencia aberto)")
    else:
        print("Sinais:")
        for s in snap.signals:
            acao = "vende" if s.color == VERMELHO else "compra"
            print(
                f"  [{s.color}={acao}/{s.side.upper()}] {s.reason}  "
                f"zona={_fmt(s.entry_zone[0])}–{_fmt(s.entry_zone[1])}  "
                f"mva={s.mva_state.value}"
            )
            for key in ("alvo_1", "alvo_2", "alvo_3"):
                if key in s.extras:
                    print(f"    {key}: {_fmt(float(s.extras[key]))}")
            print(f"    encerra → {BRANCO} (alvo, stop Renko ou 2MVA contra)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Robô de retração e projeção Fibonacci em Renko com filtro 2MVA"
    )
    p.add_argument("--symbol", default="BTC-USD")
    p.add_argument("--interval", default="5m", help="intervalo da fonte OHLC (não é Renko)")
    p.add_argument("--range", default="5d")
    p.add_argument(
        "--brick",
        type=float,
        default=150.0,
        help="tamanho do tijolo Renko (BTC mesa: 150–200; 50 é ruidoso)",
    )
    p.add_argument("--fast", type=int, default=5)
    p.add_argument("--slow", type=int, default=21)
    p.add_argument("--pivot-left", type=int, default=2)
    p.add_argument("--pivot-right", type=int, default=2)
    p.add_argument("--no-mva-filter", action="store_true")
    p.add_argument(
        "--side",
        choices=("long", "short"),
        help="posição aberta na mesa — 2MVA Renko decide hold ou BRANCO",
    )
    p.add_argument(
        "--be",
        type=float,
        default=None,
        help="preço médio / break-even da posição aberta",
    )
    p.add_argument("--json", action="store_true")
    return p


def main() -> None:
    args = build_parser().parse_args()
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
