"""Candle in a small brass holder (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("candle_candles", tile=1.2)
for i, (x, y, z) in enumerate([(0, 0, 0.686)]):
    p.candle(x, y, z, 0.46 - i % 3 * .05, 0.045)          # the same candle as in the standing candelabra
a = Adopt("candle")
a.take("brass_candleholders", h=1.2, only=("holder_01",), faces=1200, tone=(.72, .7), bare=True)
a.kit(p, 512)
a.save()
