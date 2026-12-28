"""Three-seat sofa in a carved frame (Poly Haven Sofa_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("sofa")
a.take("Sofa_01", w=6.8, d=2.7, h=3.4, faces=4200)
a.save()
