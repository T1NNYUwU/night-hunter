"""Painted glass oil lamp (Poly Haven vintage_oil_lamp, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("oilLamp")
a.take("vintage_oil_lamp", h=2, faces=3600, tone=(.75, .6))
a.save()
