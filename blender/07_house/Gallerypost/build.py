"""Gallery post, floor to ceiling beam."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import post
post("Gallerypost", 2.4, 15.4, 1.1)
