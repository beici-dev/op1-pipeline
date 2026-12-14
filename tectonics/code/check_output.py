# SPDX-License-Identifier: Apache-2.0
"""Fail loudly if the built docx has mojibake, raw markdown, or missing figures/tables."""
from __future__ import annotations

import pathlib
import sys

from docx import Document

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCX = ROOT / "build" / "paper.docx"
PDF = ROOT / "build" / "paper.pdf"


def main() -> int:
    if not DOCX.exists():
        print("missing build/paper.docx")
        return 1
    doc = Document(str(DOCX))
    text = "\n".join(p.text for p in doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text += "\n" + cell.text
    problems = []
    if "\ufffd" in text:
        problems.append("replacement character U+FFFD in docx text")
    for token in ("###", "**", "|---", "$$"):
        if token in text:
            problems.append(f"raw markdown residue {token!r}")
    if len(doc.tables) < 5:
        problems.append(f"expected 5 tables, found {len(doc.tables)}")
    if len(doc.inline_shapes) < 5:
        problems.append(f"expected 5 figures, found {len(doc.inline_shapes)}")
    if not PDF.exists():
        problems.append("missing build/paper.pdf")
    if problems:
        print("FAIL: " + "; ".join(problems))
        return 1
    print(f"OK: {len(doc.tables)} tables, {len(doc.inline_shapes)} figures, no mojibake")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
