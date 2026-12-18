"""Empty manifest keys are rejected with the offending line number."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_errors.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_errors_empty_key", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_empty_key_reports_line_number(tmp_path):
    mod = _load()
    cid = "C" + "A" * 55
    lines = [f"{k}={cid}" for k in mod.REQUIRED_IDS]
    lines += [f"{k}=1.0.0" for k in mod.VERSIONS]
    lines += ["network=testnet", "deployed_at=2026-01-01T00:00:00Z", "=value"]
    manifest = tmp_path / "contract-ids.env"
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    mod.ROOT = tmp_path
    mod.MANIFEST = manifest
    errors = mod.check_deployment_manifest()
    assert errors == [f"manifest: line {len(lines)}: empty key in '=value'"]
