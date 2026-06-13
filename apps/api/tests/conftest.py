import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages/db/src"))
sys.path.insert(0, str(ROOT / "packages/db/tests"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

_db_conf_path = ROOT / "packages/db/tests/conftest.py"
_spec = importlib.util.spec_from_file_location("db_tests_conftest", _db_conf_path)
_db_conf = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_db_conf)

db_engine = _db_conf.db_engine
db_session = _db_conf.db_session
span_status_db = _db_conf.span_status_db
