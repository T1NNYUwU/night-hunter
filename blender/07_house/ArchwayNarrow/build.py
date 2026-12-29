"""Open passage, 6 wide and 9.6 high: wooden half-columns and a carved header."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import archway
archway("ArchwayNarrow", 6, 9.6)
