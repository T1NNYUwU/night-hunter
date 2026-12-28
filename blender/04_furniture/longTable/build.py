"""Gothic table with tracery under the top (Poly Haven gothic_coffee_table, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("longTable")
a.take("gothic_coffee_table", w=3.6, d=5.4, h=2.6, faces=6500, tone=(.9, .85))
a.save()
