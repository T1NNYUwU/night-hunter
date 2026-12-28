"""Pair of three-branched brass candlesticks (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("candlesticks")
for x in (-.6, .6):
    a.take("brass_candleholders", h=1.7, only=("holder_02",), at=(x, 0, 0), faces=2600, tone=(.72, .7))
a.save()
