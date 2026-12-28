"""Pair of bare bookcases (Poly Haven wooden_bookshelf_worn, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("shelfEmpty")
for x in (-1.925, 1.925):
    a.take("wooden_bookshelf_worn", w=3.85, d=1.8, h=8, at=(x, 0, 0), faces=3000, tone=(.42, .7, 1, .85, .72))
a.save()
