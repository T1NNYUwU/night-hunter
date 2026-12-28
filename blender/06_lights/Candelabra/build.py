"""Branched brass candelabrum. The game lights it at FlameTips (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("Candelabra_candles", tile=1.2)
for i, (x, y, z) in enumerate([(0.51, 0, 1.573), (0.256, 0.447, 1.61), (0, 0, 1.835), (-0.51, 0, 1.58), (-0.26, -0.435, 1.612), (-0.261, 0.443, 1.609), (0.256, -0.444, 1.599)]):
    p.candle(x, y, z, 0.5 - i % 3 * .05, 0.045)          # the same candle as in the standing candelabra
a = Adopt("Candelabra")
a.take("brass_candleholders", h=2.4, only=("holder_03",), faces=7000, tone=(.72, .7), bare=True)
a.kit(p, 512)
a.save()
