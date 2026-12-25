#!/usr/bin/env python3
"""CITATION_VERIFY：核对文献元数据，并可选检查全文中的关键文本/数字。

数据源：
- 有 DOI 的条目 -> Crossref（api.crossref.org/works/<DOI>）
- 有页面 URL 的条目 -> 抓取页面里的 Google Scholar citation_* meta 标签
- 可选 --fulltext -> 用页面 meta 的 citation_pdf_url 或外部 scihub-cli 取全文，
  再用 pdftotext 抽取文本，检查 must_contain 里的条目

用法：
    python3 pipeline/verify_citations.py
    python3 pipeline/verify_citations.py --fulltext
    python3 pipeline/verify_citations.py --input citations.json --out docs/citation_verify.json
    python3 pipeline/verify_citations.py --markdown docs/citation_verify.auto.md

退出码：0 = PASS 或 WARN；1 = REJECT；2 = 用法/输入错误。--strict 时 WARN 也返回 1。
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = "op1-pipeline-citation-verify/0.1 (+https://github.com/beici-dev/op1-pipeline)"
PDF_MAGIC = b"%PDF-"
PAGE_DASHES = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2212"})


def normalize(value: object) -> str:
    """去变音符号、转小写、只保留字母数字词，便于标题/作者比对。"""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^0-9a-z]+", " ", text)
    return " ".join(text.split())


def normalize_pages(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).translate(PAGE_DASHES)
    text = re.sub(r"\s*-\s*", "-", text.strip())
    return text.strip().lower()


def _surname(name: str) -> str:
    """'Gavin C. Cawley' -> 'Cawley'；'Varma, S.' -> 'Varma'。"""
    name = name.strip()
    if "," in name:
        return name.split(",", 1)[0].strip()
    parts = name.split()
    return parts[-1] if parts else ""


class _MetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() != "meta":
            return
        values = {k.lower(): v for k, v in attrs if k and v is not None}
        name = (values.get("name") or values.get("property") or "").lower()
        if name.startswith("citation_") and "content" in values:
            self.meta.setdefault(name, []).append(values["content"].strip())


def observed_from_meta(meta: dict[str, list[str]]) -> dict:
    def one(key: str) -> str:
        values = meta.get(key) or []
        return values[0].strip() if values else ""

    first, last = one("citation_firstpage"), one("citation_lastpage")
    page = "-".join(x for x in (first, last) if x)
    year = one("citation_publication_date")
    m = re.search(r"\d{4}", year)
    return {
        "title": one("citation_title"),
        "container": one("citation_journal_title"),
        "year": m.group(0) if m else year,
        "volume": one("citation_volume"),
        "issue": one("citation_issue"),
        "page": page,
        "authors": list(meta.get("citation_author") or []),
        "pdf_url": one("citation_pdf_url"),
    }


def observed_from_crossref(message: dict) -> dict:
    def first(key: str) -> str:
        value = message.get(key)
        if isinstance(value, list):
            return str(value[0]) if value else ""
        return str(value) if value is not None else ""

    def year_of() -> str:
        for key in ("issued", "published-print", "published-online", "created"):
            parts = ((message.get(key) or {}).get("date-parts") or [[]])[0]
            if parts:
                return str(parts[0])
        return ""

    authors = []
    for author in message.get("author") or []:
        if isinstance(author, dict):
            name = author.get("family") or author.get("name") or ""
            if name:
                authors.append(name)
    page = str(message.get("page") or message.get("article-number") or "")
    return {
        "title": first("title"),
        "container": first("container-title"),
        "year": year_of(),
        "volume": first("volume"),
        "issue": first("issue"),
        "page": page,
        "authors": authors,
        "pdf_url": "",
    }


def compare_fields(expect: dict, observed: dict) -> dict:
    fields: dict[str, dict] = {}
    for key, expected in expect.items():
        actual = observed.get(key, "")
        record = {"expected": expected, "observed": actual}
        if key == "authors":
            expected_list = expected if isinstance(expected, list) else [expected]
            actual_list = actual if isinstance(actual, list) else ([actual] if actual else [])
            if not actual_list:
                record["status"] = "missing"
            else:
                actual_surnames = {normalize(_surname(a)) for a in actual_list}
                record["status"] = (
                    "match"
                    if all(normalize(a) in actual_surnames for a in expected_list)
                    else "mismatch"
                )
        elif not str(actual).strip():
            record["status"] = "missing"
        elif key == "page":
            record["status"] = (
                "match" if normalize_pages(expected) == normalize_pages(actual) else "mismatch"
            )
        else:
            record["status"] = (
                "match" if normalize(expected) == normalize(actual) else "mismatch"
            )
        fields[key] = record
    return fields


def verify_entry(entry: dict, *, fetch_text, fetch_json) -> dict:
    source = ""
    source_url = ""
    observed: dict = {}
    error = ""
    try:
        if entry.get("doi"):
            source = "crossref"
            doi = str(entry["doi"]).strip()
            source_url = ("https://api.crossref.org/works/"
                          + urllib.parse.quote(doi, safe="/"))
            payload = fetch_json(source_url)
            message = payload.get("message", payload) if isinstance(payload, dict) else {}
            observed = observed_from_crossref(message)
        elif entry.get("url"):
            source = "page"
            source_url = str(entry["url"]).strip()
            observed = observed_from_meta(_parse_meta(fetch_text(source_url)))
            if not observed.get("title"):
                error = "页面没有 citation_* meta 标签"
        else:
            raise ValueError("条目缺少 doi 和 url")
    except Exception as exc:  # 网络/解析失败都记为 unresolved，而不是通过
        error = str(exc)

    expected = entry.get("expect") or {}
    fields = compare_fields(expected, observed) if observed else {}
    if error:
        status = "unresolved"
    elif any(f["status"] == "mismatch" for f in fields.values()):
        status = "mismatch"
    elif any(f["status"] == "missing" for f in fields.values()):
        status = "unresolved"
    else:
        status = "verified"

    result = {
        "id": entry.get("id") or "",
        "citation": entry.get("citation") or "",
        "doi": entry.get("doi") or "",
        "url": entry.get("url") or "",
        "source": source,
        "source_url": source_url,
        "status": status,
        "fields": fields,
        "observed": observed,
    }
    if error:
        result["error"] = error
    return result


def _parse_meta(html: str) -> dict[str, list[str]]:
    parser = _MetaParser()
    parser.feed(html)
    parser.close()
    return parser.meta


# ---------- 可选全文检查 ----------

def extract_pdf_text(data: bytes) -> str:
    exe = shutil.which("pdftotext")
    if exe is None:
        raise RuntimeError("缺少 pdftotext（poppler-utils）")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(data)
        fh.flush()
        try:
            proc = subprocess.run(
                [exe, "-layout", "-enc", "UTF-8", fh.name, "-"],
                capture_output=True, timeout=120, check=False,
            )
        except (subprocess.TimeoutExpired, OSError) as exc:
            raise RuntimeError(f"pdftotext 执行失败：{exc}") from exc
    if proc.returncode != 0:
        msg = proc.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"pdftotext 失败：{msg or proc.returncode}")
    return proc.stdout.decode("utf-8", "replace")


def fetch_pdf_with_scihub_cli(doi: str, cmd: str, *, timeout: int = 600) -> bytes:
    parts = shlex.split(cmd)
    if not parts:
        raise ValueError("scihub-cli 命令为空")
    exe = shutil.which(parts[0])
    if exe is None:
        raise RuntimeError(f"未找到 scihub-cli（{parts[0]}）")
    argv = [exe, *parts[1:]]
    with tempfile.TemporaryDirectory(prefix="op1-scihub-") as tmp:
        work = Path(tmp)
        input_file = work / "input.txt"
        input_file.write_text(doi.strip() + "\n", encoding="utf-8")
        try:
            subprocess.run(
                argv + [str(input_file), "-o", str(work)],
                capture_output=True, timeout=timeout, check=False,
            )
        except (subprocess.TimeoutExpired, OSError) as exc:
            raise RuntimeError(f"scihub-cli 执行失败：{exc}") from exc
        pdfs = [p for p in work.rglob("*.pdf") if p.is_file()]
        if not pdfs:
            raise RuntimeError("scihub-cli 未产出 PDF")
        data = max(pdfs, key=lambda p: p.stat().st_size).read_bytes()
    if not data.startswith(PDF_MAGIC):
        raise RuntimeError("scihub-cli 下载结果不是 PDF")
    return data


def check_fulltext(entry: dict, observed: dict, *, fetch_bytes, extract_pdf,
                   scihub_cmd: str | None = None) -> dict | None:
    required = entry.get("must_contain") or []
    if not required:
        return None
    pdf_url = observed.get("pdf_url") or entry.get("pdf_url") or ""
    try:
        if pdf_url:
            data = fetch_bytes(pdf_url)
            via = pdf_url
        elif entry.get("doi") and scihub_cmd:
            data = fetch_pdf_with_scihub_cli(str(entry["doi"]), scihub_cmd)
            via = f"scihub-cli:{entry['doi']}"
        else:
            return {
                "status": "unavailable",
                "via": "",
                "reason": "没有 pdf_url，且未提供 --scihub-cmd",
                "checks": [],
            }
        text = normalize(extract_pdf(data))
    except Exception as exc:
        return {"status": "unavailable", "via": "", "reason": str(exc), "checks": []}

    checks = []
    for item in required:
        needle = normalize(item)
        checks.append({
            "text": item,
            "status": "match" if needle and needle in text else "missing",
        })
    return {
        "status": "verified" if all(c["status"] == "match" for c in checks) else "mismatch",
        "via": via,
        "checks": checks,
    }


# ---------- 默认网络请求 ----------

def _http_get(url: str, *, timeout: float = 30, retries: int = 3, sleep=time.sleep) -> bytes:
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"只支持 http(s) URL：{url}")
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt >= retries:
                raise RuntimeError(f"HTTP {exc.code}: {url}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt >= retries:
                raise RuntimeError(f"请求失败：{url}: {exc}") from exc
        sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"请求失败：{url}: {last_error}")


def render_markdown(report: dict) -> str:
    lines = [
        "# CITATION_VERIFY 自动核对",
        "",
        f"- 核对时间：{report['checked_at']}",
        f"- 结论：**{report['verdict']}**",
        f"- 汇总：共 {report['summary']['total']} 条，"
        f"verified {report['summary']['verified']}，"
        f"unresolved {report['summary']['unresolved']}，"
        f"mismatch {report['summary']['mismatch']}",
        "",
        "| 编号 | 文献 | 来源 | 元数据 | 全文 | 说明 |",
        "|---|---|---|---|---|---|",
    ]
    for entry in report["entries"]:
        notes = []
        for key, field in (entry.get("fields") or {}).items():
            if field["status"] != "match":
                notes.append(f"{key}: {field['status']}（期望 {field['expected']}，实际 {field['observed']}）")
        if entry.get("error"):
            notes.append(entry["error"])
        fulltext = entry.get("fulltext")
        if fulltext:
            ft = fulltext["status"]
            if ft != "verified":
                missing = [c["text"] for c in fulltext.get("checks", []) if c["status"] != "match"]
                notes.append(f"全文: {ft}" + (f"（缺 {missing}）" if missing else f"（{fulltext.get('reason', '')}）"))
        else:
            ft = "skipped"
        citation = entry.get("citation", "").replace("|", "/")
        lines.append(
            f"| {entry['id']} | {citation} | {entry['source'] or '-'} | {entry['status']} | {ft} | "
            + ("；".join(notes) if notes else "全部字段一致")
            + " |"
        )
    return "\n".join(lines) + "\n"


def verify_all(entries: list[dict], *, fetch_text, fetch_json, fulltext: bool = False,
               fetch_bytes=None, extract_pdf=extract_pdf_text,
               scihub_cmd: str | None = None) -> dict:
    results = []
    for entry in entries:
        result = verify_entry(entry, fetch_text=fetch_text, fetch_json=fetch_json)
        if fulltext:
            ft = check_fulltext(
                entry, result.get("observed") or {}, fetch_bytes=fetch_bytes,
                extract_pdf=extract_pdf, scihub_cmd=scihub_cmd,
            )
            if ft is not None:
                result["fulltext"] = ft
        results.append(result)

    mismatch = sum(1 for r in results if r["status"] == "mismatch")
    unresolved = sum(1 for r in results if r["status"] == "unresolved")
    verified = sum(1 for r in results if r["status"] == "verified")
    ft_entries = [r["fulltext"] for r in results if r.get("fulltext")]
    ft_mismatch = sum(1 for f in ft_entries if f["status"] == "mismatch")
    ft_unavailable = sum(1 for f in ft_entries if f["status"] == "unavailable")
    ft_verified = sum(1 for f in ft_entries if f["status"] == "verified")

    if mismatch or ft_mismatch:
        verdict = "REJECT"
    elif unresolved or ft_unavailable:
        verdict = "WARN"
    else:
        verdict = "PASS"
    return {
        "protocol": "op1/citation-verify/0.1",
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": verdict,
        "summary": {
            "total": len(results),
            "verified": verified,
            "unresolved": unresolved,
            "mismatch": mismatch,
            "fulltext_verified": ft_verified,
            "fulltext_mismatch": ft_mismatch,
            "fulltext_unavailable": ft_unavailable,
        },
        "entries": results,
    }


def main(argv: list[str] | None = None, *, fetch_text=None, fetch_json=None,
         fetch_bytes=None, extract_pdf=extract_pdf_text, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=ROOT / "citations.json")
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "citation_verify.json")
    ap.add_argument("--markdown", type=Path, help="可选：写一份人类可读的核对表")
    ap.add_argument("--fulltext", action="store_true", help="下载全文检查 must_contain")
    ap.add_argument("--scihub-cmd", help="可选：没有 pdf_url 的 DOI 用该命令取 PDF")
    ap.add_argument("--strict", action="store_true", help="WARN 也返回退出码 1")
    ap.add_argument("--timeout", type=float, default=30.0)
    ap.add_argument("--retries", type=int, default=3)
    args = ap.parse_args(argv)

    try:
        raw = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"读取输入失败：{exc}", file=sys.stderr)
        return 2
    entries = raw.get("entries") if isinstance(raw, dict) else raw
    if not isinstance(entries, list) or not entries:
        print("输入格式错误：需要非空的 entries 列表", file=sys.stderr)
        return 2

    def _get_bytes(url: str) -> bytes:
        return _http_get(url, timeout=args.timeout, retries=args.retries, sleep=sleep)

    def _get_text(url: str) -> str:
        return _get_bytes(url).decode("utf-8", "replace")

    def _get_json(url: str) -> dict:
        return json.loads(_get_bytes(url).decode("utf-8", "replace"))

    report = verify_all(
        entries,
        fetch_text=fetch_text or _get_text,
        fetch_json=fetch_json or _get_json,
        fulltext=args.fulltext,
        fetch_bytes=fetch_bytes or _get_bytes,
        extract_pdf=extract_pdf,
        scihub_cmd=args.scihub_cmd,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_markdown(report), encoding="utf-8")

    s = report["summary"]
    print(f"{report['verdict']}: {s['verified']}/{s['total']} verified, "
          f"{s['unresolved']} unresolved, {s['mismatch']} mismatch")
    for entry in report["entries"]:
        if entry["status"] != "verified":
            detail = entry.get("error") or ", ".join(
                f"{k}={v['status']}" for k, v in (entry.get("fields") or {}).items()
                if v["status"] != "match"
            )
            print(f"  {entry['id']}: {entry['status']}（{detail}）")
    print(f"写入 {args.out}")
    if report["verdict"] == "REJECT" or (args.strict and report["verdict"] == "WARN"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
