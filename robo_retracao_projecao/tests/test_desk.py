import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desk import advise_open_position
from src.mva2 import DualMVA, DualMVASignal
from src.signals import RobotSnapshot


def _snap(mva: DualMVASignal, last: float = 47200.0) -> RobotSnapshot:
    return RobotSnapshot(
        bricks=[],
        pivots=[],
        mva=DualMVA(fast=[1.0], slow=[0.0], state=[mva], events=[]),
        impulse=None,
        retracement=None,
        projection=None,
        signals=[],
        last_price=last,
        brick_size=150.0,
    )


class TestDesk(unittest.TestCase):
    def test_short_hold_when_bear(self):
        order = advise_open_position(_snap(DualMVASignal.BEAR), side="short", be=45720)
        self.assertEqual(order.color, "VERMELHO")
        self.assertEqual(order.action, "hold")
        self.assertTrue(order.aligned)
        self.assertAlmostEqual(order.pnl_points or 0, 45720 - 47200)

    def test_short_flat_when_bull_even_in_loss(self):
        order = advise_open_position(_snap(DualMVASignal.BULL), side="short", be=45720)
        self.assertEqual(order.color, "BRANCO")
        self.assertEqual(order.action, "flat_reenter")
        self.assertFalse(order.aligned)


if __name__ == "__main__":
    unittest.main()
