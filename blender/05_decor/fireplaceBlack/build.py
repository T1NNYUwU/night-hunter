"""Fireplace in black marble. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplaceBlack", (.24, .3, .95, 1, 1), "BlackMarble")
