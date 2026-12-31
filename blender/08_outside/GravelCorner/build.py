"""See Gravel/build.py."""
import os
NAME = "GravelCorner"
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Gravel", "build.py"), encoding="utf8").read(), "Gravel", "exec"))
