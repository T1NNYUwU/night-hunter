"""Fireplace in weathered grey stone, four small panels above. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplaceGrey", (.36, .3, .95, 1, .97), "Stone", panels=True)
