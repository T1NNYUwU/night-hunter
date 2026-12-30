"""Fireplace in black marble with brass leaves. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplaceBlack", "NightMarble", "Brass", "BlackMarble", (.75, .35, 1, .84, .52))
