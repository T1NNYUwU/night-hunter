"""Rocking chair (Poly Haven Rockingchair_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("rockingChair")
a.take("Rockingchair_01", h=3.3, faces=4500, tone=(.7, .8))
a.save()
