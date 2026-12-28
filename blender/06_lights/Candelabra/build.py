"""Branched brass candelabrum. The game lights it at FlameTips (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("Candelabra")
a.take("brass_candleholders", h=2.4, only=("holder_03",), faces=7000, tone=(.72, .7))
a.save()
