import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.mva2 import DualMVASignal, compute_dual_mva
from src.pivots import PivotKind, detect_pivots
from src.renko import build_renko
from src.signals import scan_signals


class TestMVA(unittest.TestCase):
    def test_cross_up(self):
        # cai depois sobe → gera CROSS_UP
        closes = list(range(40, 0, -1)) + list(range(1, 40))
        mva = compute_dual_mva(closes, fast_period=3, slow_period=8)
        self.assertEqual(mva.state[-1], DualMVASignal.BULL)
        self.assertTrue(any(e[1] == DualMVASignal.CROSS_UP for e in mva.events))


class TestPivots(unittest.TestCase):
    def test_detects_high_and_low(self):
        # sobe e desce o bastante para formar pivôs
        prices = [100 + i for i in range(0, 80, 10)] + [170 - i for i in range(0, 80, 10)]
        bricks = build_renko(prices, 10)
        pivots = detect_pivots(bricks, left=1, right=1)
        kinds = {p.kind for p in pivots}
        self.assertIn(PivotKind.HIGH, kinds)


class TestScan(unittest.TestCase):
    def test_scan_runs_on_synthetic(self):
        # impulso: sobe vários tijolos, depois reverte e desce (forma HIGH→LOW)
        closes = []
        px = 100.0
        for _ in range(20):
            px += 10
            closes.append(px)
        for _ in range(20):
            px -= 10
            closes.append(px)
        for _ in range(8):
            px += 10
            closes.append(px)
        snap = scan_signals(
            closes,
            brick_size=10,
            pivot_left=1,
            pivot_right=1,
            fast_period=3,
            slow_period=8,
            require_mva_align=False,
        )
        self.assertGreater(len(snap.bricks), 5)
        self.assertIsNotNone(snap.impulse)
        self.assertIsNotNone(snap.retracement)


if __name__ == "__main__":
    unittest.main()
