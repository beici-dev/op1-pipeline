# SPDX-License-Identifier: MIT
"""CITATION_VERIFY 工具回归测试（不访问网络）。"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import stat

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "verify_citations", ROOT / "pipeline" / "verify_citations.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VC = _load()

CROSSREF_R1 = {
    "message": {
        "title": ["Bias in error estimation when using cross-validation for model selection"],
        "container-title": ["BMC Bioinformatics"],
        "issued": {"date-parts": [[2006, 2, 23]]},
        "volume": "7",
        "issue": "1",
        "article-number": "91",
        "author": [{"family": "Varma"}, {"family": "Simon"}],
    }
}

META_R2_HTML = """<html><head>
<meta name="citation_title" content="On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation">
<meta name="citation_author" content="Gavin C. Cawley">
<meta name="citation_author" content="Nicola L. C. Talbot">
<meta name="citation_journal_title" content="Journal of Machine Learning Research">
<meta name="citation_volume" content="11">
<meta name="citation_issue" content="70">
<meta name="citation_firstpage" content="2079">
<meta name="citation_lastpage" content="2107">
<meta name="citation_publication_date" content="2010">
<meta name="citation_pdf_url" content="https://example.org/r2.pdf">
</head><body></body></html>"""

R1_ENTRY = {
    "id": "R1",
    "citation": "Varma & Simon 2006",
    "doi": "10.1186/1471-2105-7-91",
    "expect": {
        "title": "Bias in error estimation when using cross-validation for model selection",
        "container": "BMC Bioinformatics",
        "year": 2006,
        "volume": "7",
        "page": "91",
        "authors": ["Varma", "Simon"],
    },
}

R2_ENTRY = {
    "id": "R2",
    "citation": "Cawley & Talbot 2010",
    "url": "https://example.org/r2.html",
    "expect": {
        "title": "On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation",
        "container": "Journal of Machine Learning Research",
        "year": 2010,
        "volume": "11",
        "issue": "70",
        "page": "2079-2107",
        "authors": ["Cawley", "Talbot"],
    },
    "must_contain": ["over-fitting"],
}


def fake_json(url):
    if "10.1186/1471-2105-7-91" in url:
        return CROSSREF_R1
    raise RuntimeError(f"unexpected URL {url}")


def fake_text(url):
    if url == R2_ENTRY["url"]:
        return META_R2_HTML
    raise RuntimeError(f"HTTP 503: {url}")


def test_normalize_handles_diacritics_dashes_and_punctuation():
    assert VC.normalize("Demšar") == "demsar"
    assert VC.normalize("Scikit-learn: Machine Learning in Python") == "scikit learn machine learning in python"
    assert VC.normalize("The .632+ Bootstrap Method") == VC.normalize("The 632+ Bootstrap Method")
    assert VC.normalize_pages("2079\u20132107") == "2079-2107"


def test_crossref_entry_verified_with_article_number_as_page():
    result = VC.verify_entry(R1_ENTRY, fetch_text=fake_text, fetch_json=fake_json)
    assert result["status"] == "verified"
    assert result["source"] == "crossref"
    assert result["observed"]["page"] == "91"
    assert all(f["status"] == "match" for f in result["fields"].values())


def test_meta_page_entry_verified_and_captures_pdf_url():
    result = VC.verify_entry(R2_ENTRY, fetch_text=fake_text, fetch_json=fake_json)
    assert result["status"] == "verified"
    assert result["source"] == "page"
    assert result["observed"]["pdf_url"] == "https://example.org/r2.pdf"
    assert result["observed"]["page"] == "2079-2107"


def test_diacritic_author_matches_ascii_expected():
    entry = {
        "id": "R4",
        "url": "https://example.org/r4.html",
        "expect": {"title": "Statistical Comparisons", "authors": ["Demsar"]},
    }
    html = ('<meta name="citation_title" content="Statistical Comparisons">'
            '<meta name="citation_author" content="Janez Demšar">')
    result = VC.verify_entry(entry, fetch_text=lambda url: html, fetch_json=fake_json)
    assert result["status"] == "verified"


def test_title_mismatch_rejects(tmp_path):
    entry = dict(R1_ENTRY, expect=dict(R1_ENTRY["expect"], title="Wrong title"))
    inp = tmp_path / "citations.json"
    out = tmp_path / "report.json"
    inp.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
    code = VC.main(["--input", str(inp), "--out", str(out)],
                   fetch_text=fake_text, fetch_json=fake_json, sleep=lambda s: None)
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"] == "REJECT"
    assert report["summary"]["mismatch"] == 1
    assert report["entries"][0]["fields"]["title"]["status"] == "mismatch"


def test_missing_field_is_unresolved_warn_and_strict_fails(tmp_path):
    payload = {"message": dict(CROSSREF_R1["message"])}
    del payload["message"]["article-number"]
    entry = dict(R1_ENTRY)
    inp = tmp_path / "citations.json"
    inp.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
    out = tmp_path / "report.json"
    args = ["--input", str(inp), "--out", str(out)]
    code = VC.main(args, fetch_text=fake_text, fetch_json=lambda url: payload,
                   sleep=lambda s: None)
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"] == "WARN"
    assert report["entries"][0]["status"] == "unresolved"
    assert report["entries"][0]["fields"]["page"]["status"] == "missing"
    assert VC.main(args + ["--strict"], fetch_text=fake_text,
                   fetch_json=lambda url: payload, sleep=lambda s: None) == 1


def test_page_fetch_error_is_unresolved():
    entry = dict(R2_ENTRY, url="https://example.org/missing.html")
    result = VC.verify_entry(entry, fetch_text=fake_text, fetch_json=fake_json)
    assert result["status"] == "unresolved"
    assert "HTTP 503" in result["error"]


def test_fulltext_verifies_and_rejects_missing_text():
    entry = dict(R2_ENTRY, must_contain=["random search", "Friedman"])
    report = VC.verify_all(
        [entry], fetch_text=fake_text, fetch_json=fake_json, fulltext=True,
        fetch_bytes=lambda url: b"%PDF-1.4 fixture",
        extract_pdf=lambda data: "Random Search and the Friedman test",
    )
    assert report["verdict"] == "PASS"
    assert report["summary"]["fulltext_verified"] == 1
    assert report["entries"][0]["fulltext"]["status"] == "verified"

    report = VC.verify_all(
        [entry], fetch_text=fake_text, fetch_json=fake_json, fulltext=True,
        fetch_bytes=lambda url: b"%PDF-1.4 fixture",
        extract_pdf=lambda data: "Random Search only",
    )
    assert report["verdict"] == "REJECT"
    assert report["entries"][0]["fulltext"]["status"] == "mismatch"
    checks = {c["text"]: c["status"] for c in report["entries"][0]["fulltext"]["checks"]}
    assert checks == {"random search": "match", "Friedman": "missing"}


def test_fulltext_scihub_cli_fallback(tmp_path):
    fake = tmp_path / "fake-scihub-cli"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        "out = Path(args[args.index('-o') + 1])\n"
        "out.mkdir(parents=True, exist_ok=True)\n"
        "(out / '[2006] - Fixture.pdf').write_bytes(b'%PDF-1.4\\n%fixture\\n')\n",
        encoding="utf-8",
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    entry = dict(R1_ENTRY, must_contain=["Varma"])
    report = VC.verify_all(
        [entry], fetch_text=fake_text, fetch_json=fake_json, fulltext=True,
        fetch_bytes=lambda url: (_ for _ in ()).throw(AssertionError("不应下载 pdf_url")),
        extract_pdf=lambda data: "Varma and Simon",
        scihub_cmd=str(fake),
    )
    ft = report["entries"][0]["fulltext"]
    assert ft["status"] == "verified"
    assert ft["via"].startswith("scihub-cli:")
    assert report["verdict"] == "PASS"


def test_cli_writes_json_and_markdown_with_fulltext(tmp_path):
    inp = tmp_path / "citations.json"
    out = tmp_path / "report.json"
    md = tmp_path / "report.md"
    inp.write_text(json.dumps({"entries": [R2_ENTRY]}), encoding="utf-8")
    code = VC.main(
        ["--input", str(inp), "--out", str(out), "--markdown", str(md), "--fulltext"],
        fetch_text=fake_text, fetch_json=fake_json, sleep=lambda s: None,
        fetch_bytes=lambda url: b"%PDF-1.4 fixture",
        extract_pdf=lambda data: "On Over-fitting in Model Selection",
    )
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["protocol"] == "op1/citation-verify/0.1"
    assert report["verdict"] == "PASS"
    text = md.read_text(encoding="utf-8")
    assert "| R2 |" in text and "PASS" in text and "verified" in text


def test_bad_input_returns_2(tmp_path):
    out = tmp_path / "report.json"
    assert VC.main(["--input", str(tmp_path / "missing.json"), "--out", str(out)],
                   sleep=lambda s: None) == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert VC.main(["--input", str(bad), "--out", str(out)], sleep=lambda s: None) == 2
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"entries": []}), encoding="utf-8")
    assert VC.main(["--input", str(empty), "--out", str(out)], sleep=lambda s: None) == 2


def test_repo_citation_manifest_shape():
    data = json.loads((ROOT / "citations.json").read_text(encoding="utf-8"))
    entries = data["entries"]
    assert [e["id"] for e in entries] == ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
    for entry in entries:
        assert entry.get("doi") or entry.get("url")
        assert entry.get("expect")


def test_generated_citation_report_is_consistent_with_manifest():
    manifest = json.loads((ROOT / "citations.json").read_text(encoding="utf-8"))
    report = json.loads((ROOT / "docs" / "citation_verify.json").read_text(encoding="utf-8"))
    assert report["protocol"] == "op1/citation-verify/0.1"
    assert report["verdict"] == "PASS"
    assert report["summary"]["total"] == len(manifest["entries"])
    assert [e["id"] for e in report["entries"]] == [e["id"] for e in manifest["entries"]]
    assert all(e["status"] == "verified" for e in report["entries"])
    assert (ROOT / "docs" / "citation_verify.auto.md").is_file()
