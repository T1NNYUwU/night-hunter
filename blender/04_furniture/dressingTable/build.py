"""Carved console with an arched mirror leaning on the wall (Poly Haven ClassicConsole_01 and ornate_mirror_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("dressingTable")
a.take("ClassicConsole_01", w=4.4, d=1.7, h=2.8, faces=6500, tone=(1, .85))
a.take("ornate_mirror_01", h=3.4, at=(0, .62, 2.79), tilt=0, faces=3800, tone=(.72, .7))
a.save()
