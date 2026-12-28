"""Arched mirror in a gilt frame. Hung by its middle (Poly Haven ornate_mirror_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("mirror")
a.take("ornate_mirror_01", h=4.8, at=(0, -.08, -2.4), faces=4500, tone=(.72, .7))
a.save(floor=False)
