"""Fireplace in dark carved oak. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplaceOak", (.5, .3, .36, .25, .21), "Wood")
