"""Load NVDA's real object metaclass without starting the Windows runtime."""
import importlib.util
import sys
from types import SimpleNamespace
from unittest.mock import patch


def install_base_object(nvda_source):
    spec = importlib.util.spec_from_file_location("baseObject", nvda_source / "baseObject.py")
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load NVDA baseObject from {nvda_source}")
    module = importlib.util.module_from_spec(spec)
    stubs = {
        "baseObject": module,
        "garbageHandler": SimpleNamespace(TrackedObject=object),
        "logHandler": SimpleNamespace(log=SimpleNamespace(warning=lambda *args: None)),
    }
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(module)
    sys.modules["baseObject"] = module
    return module
