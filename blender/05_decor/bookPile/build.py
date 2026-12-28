"""Three old books lying on each other and one leaning on them (Poly Haven book_encyclopedia_set_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("bookPile")
z = 0
for n, spin, tone in ((13, 4, (.4, .5)), (17, -9, (.38, .4, .8, 1, .8)), (5, 14, (.4, .3, 1, .6, .55))):
    a.take("book_encyclopedia_set_01", k=4, only=(f"_book{n:02}",), roll=90, spin=spin, at=(0, 0, z), faces=700, tone=tone)
    z += {13: .147, 17: .15, 5: .1}[n]
a.save()
