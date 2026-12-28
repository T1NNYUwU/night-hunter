"""Upper hall window, glass 9 x 9.5."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import window
window("WindowLarge", 9, 9.5)
