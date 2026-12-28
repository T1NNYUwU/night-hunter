"""Slimmer post at the stair landing."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import post
post("Landingpost", 1.6, 15.8, 1.1)
