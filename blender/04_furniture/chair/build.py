"""Carved oak chair with a boxed seat (Poly Haven gallinera_chair, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("chair")
a.take("gallinera_chair", h=3.5, faces=3600)
a.save()
