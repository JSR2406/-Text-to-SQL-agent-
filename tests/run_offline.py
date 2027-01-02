"""Run offline SQL contracts without installing or importing any provider SDK."""
import sys
import types
import unittest
from pathlib import Path

# Production provider initialization is intentionally unavailable in this test.
google = types.ModuleType("google")
genai = types.ModuleType("google.generativeai")
def forbidden(*args,**kwargs):
    raise AssertionError("Live provider SDK must not be used by offline contracts")
genai.configure = forbidden
genai.GenerativeModel = forbidden
google.generativeai = genai
sys.modules["google"] = google
sys.modules["google.generativeai"] = genai

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root/"tests"),pattern="test_sql_safety.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
