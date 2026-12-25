# SPDX-License-Identifier: MIT
"""Create and publish the first Zenodo record for OP1.

    python pipeline/zenodo_release.py create
    python pipeline/zenodo_release.py publish

The token is read from ZENODO_TOKEN and passed to curl on stdin; it is never printed or stored.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECORD_ID = None
CONCEPT_DOI = None
NEW_VERSION = "0.1.0"
TAG = "v0.1.0"
REPO_URL = "https://github.com/beici-dev/op1-pipeline"
TITLE = "OP1: a 26-stage, multi-model research pipeline with a number-provenance gate"
DESCRIPTION = (
    "A research pipeline that turns topic, literature, hypotheses, experiments and drafting into a "
    "26-stage state machine. Each stage is routed to one of six models on a single key, and the "
    "manuscript may only print numbers rendered by named slots from result files; a build with an "
    "unbound decimal is rejected. The archive includes the example paper 'The price of leaving "
    "hyperparameter selection in the loop: cross-validation optimism as a function of search space "
    "and sample size', its 800-run results (293,080 model fits), the 131/131 number audit, the router "
    "smoke test, and the stage plans and reviews. Version 0.1.0 is the first packaged release."
)
ZIP_NAME = "op1-pipeline.zip"
_TMP = pathlib.Path(tempfile.gettempdir())
ZIP_PATH = pathlib.Path(os.environ.get("OP1_ZIP_PATH", ROOT / "dist" / "op1-pipeline.zip"))
STATE = pathlib.Path(os.environ.get("OP1_ZENODO_STATE", _TMP / "zenodo_state_op1.json"))
API = "https://zenodo.org/api"
TODAY = "2026-12-14"
CURL = os.environ.get("CURL") or shutil.which("curl") or "curl"
PROXY = os.environ.get("ZENODO_PROXY", "")


class Resp:
    def __init__(self, status: int, text: str):
        self.status_code = status
        self.text = text

    def json(self) -> dict:
        return json.loads(self.text) if self.text.strip() else {}


def token() -> str:
    tok = os.environ.get("ZENODO_TOKEN", "")
    if not tok:
        sys.exit("ZENODO_TOKEN is not set")
    return tok


def _once(method: str, url: str, timeout: int, *, body=None, upload=None) -> Resp:
    cfg = f'header = "Authorization: Bearer {token()}"\n'
    args = [CURL, "-sS", "--max-time", str(timeout), "-K", "-", "-w", "\n%{http_code}",
            "-X", method, url]
    tmp = None
    try:
        if body is not None:
            tmp = pathlib.Path(tempfile.gettempdir()) / f"zen_{uuid.uuid4().hex}.json"
            tmp.write_text(json.dumps(body), encoding="utf-8")
            args += ["-H", "Content-Type: application/json", "--data-binary", f"@{tmp}"]
        if upload is not None:
            name, path = upload
            args += ["--form", f"name={name}", "--form", f"file=@{path}"]
        proc = subprocess.run(args, input=cfg, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout + 30)
    finally:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass
    out = proc.stdout or ""
    body_text, sep, code = out.rpartition("\n")
    try:
        status = int(code) if sep else 0
    except ValueError:
        status = 0
    if proc.returncode != 0 or not (200 <= status < 300):
        body_text = body_text or proc.stderr.strip()
        status = status or 0
    return Resp(status, body_text)


def req(method: str, url: str, timeout: int = 60, **kw) -> Resp:
    last = Resp(0, "no attempt")
    for attempt in range(8):
        # direct first; alternate with the optional proxy when one is configured
        try:
            use_proxy = attempt % 2 == 1 and bool(PROXY)
            r = _with_proxy(method, url, timeout, **kw) if use_proxy else _once(
                method, url, timeout, **kw)
        except subprocess.TimeoutExpired as exc:
            r = Resp(0, f"timeout {exc}")
        except Exception as exc:  # noqa: BLE001
            r = Resp(0, f"{type(exc).__name__}: {exc}")
        if r.status_code >= 200:
            return r
        last = r
        time.sleep(3 + attempt * 2)
    return last


def _with_proxy(method: str, url: str, timeout: int, **kw) -> Resp:
    proxy = PROXY
    if not proxy:
        return _once(method, url, timeout, **kw)
    cfg = f'header = "Authorization: Bearer {token()}"\n'
    args = [CURL, "-sS", "--max-time", str(timeout), "--proxy", proxy, "-K", "-",
            "-w", "\n%{http_code}", "-X", method, url]
    tmp = None
    try:
        body = kw.get("body")
        upload = kw.get("upload")
        if body is not None:
            tmp = pathlib.Path(tempfile.gettempdir()) / f"zen_{uuid.uuid4().hex}.json"
            tmp.write_text(json.dumps(body), encoding="utf-8")
            args += ["-H", "Content-Type: application/json", "--data-binary", f"@{tmp}"]
        if upload is not None:
            name, path = upload
            args += ["--form", f"name={name}", "--form", f"file=@{path}"]
        proc = subprocess.run(args, input=cfg, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout + 30)
    finally:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass
    out = proc.stdout or ""
    body_text, sep, code = out.rpartition("\n")
    try:
        status = int(code) if sep else 0
    except ValueError:
        status = 0
    if proc.returncode != 0 or not (200 <= status < 300):
        body_text = body_text or proc.stderr.strip()
        status = status or 0
    return Resp(status, body_text)


def check(r: Resp, what: str) -> dict:
    if not (200 <= r.status_code < 300):
        print(f"ERROR {what}: HTTP {r.status_code}")
        print(r.text[:800])
        sys.exit(1)
    try:
        return r.json()
    except ValueError:
        return {}


def metadata() -> dict:
    return {
        "title": TITLE,
        "description": DESCRIPTION,
        "version": NEW_VERSION,
        "publication_date": TODAY,
        "upload_type": "software",
        "creators": [{"name": "beici-dev"}],
        "license": "cc-by-4.0",
        "keywords": ["research pipeline", "cross-validation", "provenance", "reproducibility"],
        "related_identifiers": [{
            "identifier": f"{REPO_URL}/tree/{TAG}",
            "relation": "isSupplementTo",
            "scheme": "url",
            "resource_type": "software",
        }],
    }


def create() -> None:
    r = req("POST", f"{API}/deposit/depositions", 60, body={"metadata": metadata()})
    d = check(r, "create deposition")
    draft_id = str(d.get("id"))
    md = d.get("metadata", {})
    pr = md.get("prereserve_doi") or {}
    doi = pr.get("doi") if isinstance(pr, dict) else None
    state = {"draft_id": draft_id, "reserved_doi": doi, "version": NEW_VERSION, "tag": TAG}
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state, indent=2))
    print("files:", d.get("files", []))


def publish() -> None:
    state = json.loads(STATE.read_text(encoding="utf-8"))
    draft_id = state["draft_id"]
    base = f"{API}/deposit/depositions/{draft_id}"
    check(req("GET", base, 60), "get draft")
    check(req("PUT", base, 60, body={"metadata": metadata()}), "update metadata")
    files = check(req("GET", f"{base}/files", 60), "list files")
    for f in files:
        check(req("DELETE", f"{base}/files/{f.get('id')}", 60), "delete file")
    if not ZIP_PATH.exists():
        sys.exit(f"missing {ZIP_PATH}")
    data = ZIP_PATH.read_bytes()
    check(req("POST", f"{base}/files", 900, upload=(ZIP_NAME, ZIP_PATH)), "upload zip")
    digest = hashlib.sha256(data).hexdigest()
    print(f"uploaded {ZIP_NAME}: {len(data)} bytes sha256 {digest}")
    pub = check(req("POST", f"{base}/actions/publish", 180), "publish")
    record_id = str(pub.get("record_id") or pub.get("id") or draft_id)
    rec = check(req("GET", f"{API}/records/{record_id}", 60), "get published record")
    state.update({"published": True, "record_id": record_id, "doi": rec.get("doi"),
                  "conceptdoi": rec.get("conceptdoi"),
                  "url": f"https://zenodo.org/records/{record_id}",
                  "files": [{"name": ZIP_NAME, "bytes": len(data), "sha256": digest}]})
    STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state, indent=2))


if __name__ == "__main__":
    import traceback
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if mode == "create":
            create()
        elif mode == "publish":
            publish()
        else:
            sys.exit("usage: zenodo_release.py create|publish")
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        traceback.print_exc(file=sys.stdout)
        sys.exit(1)
