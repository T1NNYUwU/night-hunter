"""Candle in a small brass holder (Poly Haven brass_candleholders, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("candle")
a.take("brass_candleholders", h=1.2, only=("holder_01",), faces=1200, tone=(.72, .7))
a.save()
