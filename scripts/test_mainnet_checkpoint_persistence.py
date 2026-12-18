"""Each mainnet contract must have its checkpoint uploaded before the next starts."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "mainnet-deploy.yml"
PKGS = ("vault_registry", "access_lease", "subscription")


def _steps():
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return next(iter(doc["jobs"].values()))["steps"]


def test_checkpoint_uploaded_after_each_contract_before_next():
    steps = _steps()
    idx = {}
    for n, step in enumerate(steps):
        run = step.get("run", "")
        m = re.search(r"mainnet-deploy-contract\.sh (\w+)", run)
        if m:
            idx[("deploy", m.group(1))] = n
        name = step.get("with", {}).get("name", "")
        if name.startswith("mainnet-deploy-checkpoint-"):
            assert step.get("if") == "always()"
            idx[("upload", name.rsplit("-", 1)[0] and name[len("mainnet-deploy-checkpoint-"):])] = n
    for a, b in zip(PKGS, PKGS[1:]):
        # A failure of contract `a` (stub deploy) still uploads its checkpoint,
        # and the upload precedes the deploy step of contract `b`.
        assert idx[("deploy", a)] < idx[("upload", a)] < idx[("deploy", b)]
    assert idx[("deploy", PKGS[-1])] < idx[("upload", PKGS[-1])]
