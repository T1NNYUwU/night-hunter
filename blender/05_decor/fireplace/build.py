"""Fireplace in old cream marble. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplace", "OldMarble", "OldMarble", "Stone", (1.5, .12, 1, .93, .82))
