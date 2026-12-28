"""One turned baluster. Used by the hundred, so it stays light."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Asset_Baluster", tile=2, fine=.5)
p.box("Wood", (.58, .58, .5), (0, 0, .25))
p.lathe("Wood", [(.24, .5), (.27, .58), (.17, .68), (.2, .78), (.28, 1.25), (.24, 1.75), (.12, 2.5), (.1, 3.2), (.17, 3.32), (.11, 3.42), (.2, 3.6), (.24, 3.75), (.24, 3.9)], (0, 0, 0), 9)
p.box("Wood", (.6, .6, .5), (0, 0, 4.15))
p.save(size=(.6, 4.4, .6), pixels=512)
