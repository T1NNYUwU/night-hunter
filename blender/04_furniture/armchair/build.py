"""Upholstered armchair in a carved frame (Poly Haven ArmChair_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("armchair")
a.take("ArmChair_01", h=3.5, faces=4500)
a.save()
