import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
for p in (LAB / "rdzen", LAB):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
