import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "packages" / "smartapi-client" / "src"))
sys.path.insert(0, str(root / "packages" / "correlation-core" / "src"))
