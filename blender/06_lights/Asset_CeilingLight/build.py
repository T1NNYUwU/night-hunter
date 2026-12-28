"""Wrought lantern with crackled glass (Poly Haven lantern_chandelier_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("Asset_CeilingLight")
a.panes = "bowl"
a.take("lantern_chandelier_01", h=3.6, faces=5500, tone=(.8, .75))
a.save()
