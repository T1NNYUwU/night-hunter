"""Pair of three-branched brass candlesticks (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("candlesticks_candles", tile=1.2)
for i, (x, y, z) in enumerate([(-1.076, 0, 1.073), (-0.6, 0, 1.152), (-0.123, 0, 1.071), (0.124, 0, 1.073), (0.6, 0, 1.152), (1.077, 0, 1.071)]):
    p.candle(x, y, z, 0.52 - i % 3 * .05, 0.048)          # the same candle as in the standing candelabra
a = Adopt("candlesticks")
for x in (-.6, .6):
    a.take("brass_candleholders", h=1.7, only=("holder_02",), at=(x, 0, 0), faces=2600, tone=(.72, .7), bare=True)
a.kit(p, 512)
a.save()
