"""Turn customer uploads into short, scrubbed summaries the council and the report can use.

Every excerpt goes through atlasforge.scrub (secrets + PII) before it can reach any prompt, file or email.
Supported: csv, tsv, xlsx, json, txt, md, pdf (text layer). Anything else is recorded but not read.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

try:
    from atlasforge.scrub import scrub as _scrub
except Exception:  # noqa: BLE001 - the stack check reports this; never send unscrubbed text
    _scrub = None

ALLOWED = {".csv", ".tsv", ".xlsx", ".json", ".txt", ".md", ".pdf"}
EXCERPT_CHARS = 1800


def scrub(text: str) -> tuple[str, int]:
    if _scrub is None:
        raise RuntimeError("atlasforge.scrub is not importable: refusing to process customer text unscrubbed")
    out, findings = _scrub(text, pii=True)
    return out, len(findings)


def _table_summary(rows: list[list[str]]) -> dict:
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        return {"rows": 0, "columns": [], "preview": ""}
    header = [str(c).strip() or f"col{i + 1}" for i, c in enumerate(rows[0])]
    body = rows[1:]
    filled = {h: sum(1 for r in body if i < len(r) and str(r[i]).strip()) for i, h in enumerate(header)}
    preview = "\n".join(", ".join(str(c) for c in r[:8]) for r in rows[:8])
    return {"rows": len(body), "columns": header[:40],
            "completeness": {h: round(filled[h] / len(body), 2) if body else 0 for h in header[:40]},
            "preview": preview}


def summarise(path: Path, original_name: str) -> dict:
    ext = Path(original_name).suffix.lower()
    info: dict = {"name": original_name, "type": ext.lstrip("."), "bytes": path.stat().st_size, "parsed": False}
    text = ""
    try:
        if ext in (".csv", ".tsv"):
            raw = path.read_text(encoding="utf-8", errors="replace")
            rows = list(csv.reader(io.StringIO(raw), delimiter="\t" if ext == ".tsv" else ","))
            info.update(_table_summary(rows))
            text = info.pop("preview")
        elif ext == ".xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            sheets = []
            for ws in wb.worksheets[:5]:
                rows = [["" if c is None else str(c) for c in r] for _, r in zip(range(2000), ws.iter_rows(values_only=True))]
                s = _table_summary(rows)
                sheets.append({"sheet": ws.title, "rows": s["rows"], "columns": s["columns"]})
                text += f"[sheet {ws.title}]\n{s['preview']}\n"
            info["sheets"] = sheets
        elif ext == ".json":
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            info["shape"] = type(data).__name__ + (f"[{len(data)}]" if isinstance(data, (list, dict)) else "")
            text = json.dumps(data, indent=1)[:EXCERPT_CHARS * 2]
        elif ext in (".txt", ".md"):
            text = path.read_text(encoding="utf-8", errors="replace")
            info["words"] = len(text.split())
        elif ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            info["pages"] = len(reader.pages)
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:10])
            info["words"] = len(text.split())
        else:
            info["note"] = "stored, not read (unsupported type)"
            return info
        excerpt, redactions = scrub(text[:EXCERPT_CHARS * 3])
        info["excerpt"] = excerpt[:EXCERPT_CHARS]
        info["redactions"] = redactions
        info["parsed"] = True
    except Exception as e:  # noqa: BLE001 - one bad file must not stop the assessment
        info["note"] = f"could not read: {type(e).__name__}"
    return info
