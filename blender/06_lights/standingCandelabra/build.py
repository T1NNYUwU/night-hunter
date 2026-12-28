"""Tall floor candelabrum in dull pewter: five candles on long curling arms."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("standingCandelabra", tile=2)
for i in range(3):
    p.m = turn("Z", 90 + i * 120)
    p.tube("Iron", [(0, 0, .75), (.2, 0, .55), (.42, 0, .32), (.55, 0, .06), (.66, 0, .1)], .045, 6, .03)
    p.tube("Iron", [(x, 0, z) for x, z in spiral(.24, .3, .13, 60, 1.2)], .022, 5)
    p.ball("Iron", (.12, .12, .1), (.55, 0, .05))
p.m = None
p.lathe("Iron", [(.05, .4), (.12, .55), (.07, .75), (.14, .9), (.06, 1.05), (.045, 1.4), (.045, 2.4), (.1, 2.52), (.045, 2.64), (.045, 3.3), (.12, 3.45), (.2, 3.55), (.08, 3.72), (.06, 3.95), (.12, 4.3), (.06, 4.6), (.05, 4.72), (.14, 4.8), (.14, 4.84), (.06, 4.85)], (0, 0, 0), 12, (True, True))
p.candle(0, 0, 4.83, 1.17, .075)
for i, a in enumerate((0, 180, 40, 140)):
    c, s = math.cos(math.radians(a)), -math.sin(math.radians(a)) if i > 1 else 0
    L = 1.0 if i < 2 else .8
    z = 4.45 if i < 2 else 4.2
    p.tube("Iron", [(c * d * L, s * d * L, h) for d, h in ((.05, 3.6), (.3, 3.35), (.6, 3.5), (.85, 3.95), (1, z - .1))], .035, 6, .025)
    p.tube("Iron", [(c * L * x, s * L * x, h) for x, h in spiral(.42, 3.72, .17, 250, 1.3)], .018, 5)
    p.lathe("Iron", [(.03, z - .14), (.12, z - .05), (.13, z - .01), (.06, z)], (c * L, s * L, 0), 10, (False, True))
    p.candle(c * L, s * L, z - .02, 1.1 - i * .08, .065)
p.save(size=None)
