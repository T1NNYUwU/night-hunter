"""Fireplace in weathered grey stone, four small panels above. The build is in _kit/hearth.py."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from hearth import hearth

hearth("fireplaceGrey", "Stone", "Stone", "Stone", (1.0, .05), panels=True)
