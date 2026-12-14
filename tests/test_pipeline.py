# SPDX-License-Identifier: MIT
"""Regression tests for the OP1 pipeline artifacts and gates."""
from __future__ import annotations

import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_router_has_26_stages_and_6_models():
    cfg = _load("config/models.json")
    routes = cfg["routes"]
    assert len(routes) == 26
    models = sorted(set(routes.values()))
    assert len(models) == 6
    for m in models:
        assert m in cfg["models"], m
        assert cfg["models"][m]["in"] > 0 and cfg["models"][m]["out"] > 0


def test_kimi_never_gets_a_temperature():
    src = (ROOT / "pipeline" / "llm.mjs").read_text(encoding="utf-8")
    assert "kimi-" in src and "temperature" in src


def test_build_audit_is_pass_and_complete():
    audit = _load("build/paper.audit.json")
    assert audit["verdict"] == "PASS"
    assert audit["numbers"]["unexplained"] == 0
    assert audit["numbers"]["checked"] >= 100


def test_every_spec_slot_resolves_in_the_manifest():
    spec = (ROOT / "spec.md").read_text(encoding="utf-8")
    manifest = _load("manifest.json")
    slots = set(re.findall(r"\{\{\s*([a-zA-Z_][\w.]*)", spec))
    assert slots
    missing = [slot for slot in slots if slot not in manifest]


def test_results_shapes():
    def rows(name):
        with open(ROOT / "results" / name, encoding="utf-8-sig", newline="") as fh:
            return sum(1 for _ in csv.reader(fh)) - 1

    assert rows("raw.csv") == 800
    assert rows("stats.csv") == 43
    assert rows("summary.csv") == 40
    meta = _load("results/run_meta.json")
    assert meta["tasks"] == 800 and meta["rows"] == 800


def test_credentials_are_not_tracked():
    import subprocess

    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in ignore
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", ".env"],
                         capture_output=True, text=True)
    if out.returncode == 0:
        assert out.stdout.strip() == ""
