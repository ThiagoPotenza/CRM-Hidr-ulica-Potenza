"""Robô de retração e projeção Fibonacci sobre Renko + filtro 2MVA."""

from .desk import DeskOrder, advise_open_position
from .fibonacci import FibLevels, compute_projection, compute_retracement
from .mva2 import DualMVA, DualMVASignal
from .pivots import Pivot, PivotKind, detect_pivots
from .renko import RenkoBrick, build_renko
from .signals import RobotSignal, scan_signals

__all__ = [
    "DeskOrder",
    "DualMVA",
    "DualMVASignal",
    "FibLevels",
    "Pivot",
    "PivotKind",
    "RenkoBrick",
    "RobotSignal",
    "advise_open_position",
    "build_renko",
    "compute_projection",
    "compute_retracement",
    "detect_pivots",
    "scan_signals",
]
