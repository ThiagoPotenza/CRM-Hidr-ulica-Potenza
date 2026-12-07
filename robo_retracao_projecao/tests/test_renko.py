import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.renko import build_renko


class TestRenko(unittest.TestCase):
    def test_continuation_up(self):
        # sobe 3 tijolos de 10
        closes = [100, 110, 120, 130]
        bricks = build_renko(closes, 10)
        self.assertEqual(len(bricks), 3)
        self.assertTrue(all(b.direction == 1 for b in bricks))
        self.assertEqual(bricks[-1].close, 130)

    def test_reversal_needs_two_bricks(self):
        # sobe 1, depois cai o suficiente para reverter
        closes = [100, 110, 90]  # 110 forma +1; 90 <= 110-20 → reversão
        bricks = build_renko(closes, 10)
        self.assertGreaterEqual(len(bricks), 2)
        self.assertEqual(bricks[0].direction, 1)
        self.assertEqual(bricks[1].direction, -1)

    def test_invalid_brick(self):
        with self.assertRaises(ValueError):
            build_renko([1, 2, 3], 0)


if __name__ == "__main__":
    unittest.main()
