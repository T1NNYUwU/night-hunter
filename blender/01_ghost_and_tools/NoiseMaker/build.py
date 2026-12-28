"""Alarm clock with two bells, thrown to make noise (Poly Haven alarm_clock_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("NoiseMaker")
a.part("Handle")
a.take("alarm_clock_01", h=.95, faces=5000, tone=(.55, .35))
a.save()
