"""Glazed dresser (Poly Haven vintage_cabinet_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("displayCase")
a.take("vintage_cabinet_01", w=5.4, d=2.0, h=6.6, faces=11000)
a.save()
