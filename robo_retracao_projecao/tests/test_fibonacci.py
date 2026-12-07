import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.fibonacci import compute_projection, compute_retracement


class TestFibonacci(unittest.TestCase):
    def test_retracement_up_move(self):
        # A=100 → B=200: 0%=200, 50%=150, 100%=100
        fib = compute_retracement(100, 200)
        self.assertAlmostEqual(fib.levels["0.0"], 200)
        self.assertAlmostEqual(fib.levels["0.5"], 150)
        self.assertAlmostEqual(fib.levels["0.618"], 200 - 100 * 0.618)
        self.assertAlmostEqual(fib.levels["1.0"], 100)
        self.assertEqual(fib.direction, 1)

    def test_retracement_down_move(self):
        # A=200 → B=100: 0%=100, 50%=150, 100%=200
        fib = compute_retracement(200, 100)
        self.assertAlmostEqual(fib.levels["0.0"], 100)
        self.assertAlmostEqual(fib.levels["0.5"], 150)
        self.assertAlmostEqual(fib.levels["1.0"], 200)
        self.assertEqual(fib.direction, -1)

    def test_projection_targets(self):
        proj = compute_projection(100, 200)
        # span=100, from B=200: 100% → 300, 161.8% → 361.8
        self.assertAlmostEqual(proj.levels["1.0"], 300)
        self.assertAlmostEqual(proj.levels["1.618"], 200 + 100 * 1.618)


if __name__ == "__main__":
    unittest.main()
