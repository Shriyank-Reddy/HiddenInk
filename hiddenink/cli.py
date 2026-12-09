"""Command line interface: scan one resume or a whole folder.

    hiddenink scan resume.pdf
    hiddenink scan inbox/ --json -o report.json
    hiddenink scan inbox/ --fail-on medium

Exit codes: 0 = every document below --fail-on, 1 = at least one at or above it,
2 = an input could not be read (it is reported, the other files are still scanned).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .scoring import scan

SUPPORTED = {".pdf", ".docx"}
MAX_FILE_BYTES = 20 * 1024 * 1024
RANK = {"Low": 0, "Medium": 1, "High": 2}
FAIL_ON = {"medium": 1, "high": 2, "never": 99}


def collect(paths: list[str]) -> list[Path]:
    """Expand folders (recursively) into the PDF/DOCX files inside them."""
    files: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix.lower() in SUPPORTED and f.is_file())
        else:
            files.append(p)
    return files


def scan_file(path: Path) -> dict:
    """Scan one file and return a JSON-friendly report (or an ``error`` entry)."""
    try:
        if not path.is_file():
            raise ValueError("no such file")
        if path.suffix.lower() not in SUPPORTED:
            raise ValueError(f"unsupported file type {path.suffix or '(none)'}; use PDF or DOCX")
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError(f"file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB")
        result = scan(path)
    except ValueError as err:
        return {"file": str(path), "error": str(err).removeprefix(f"{path}: ")}
    return {
        "file": str(path),
        "score": result.score,
        "level": result.level,
        "findings": [
            {"technique": f.technique, "intent": f.intent, "intent_score": round(f.intent_score, 3),
             "points": f.points, "reason": f.reason, "hidden_text": f.text}
            for f in result.findings
        ],
    }


def _print_table(reports: list[dict]) -> None:
    for r in reports:
        if "error" in r:
            print(f"ERROR   {r['file']}: {r['error']}")
            continue
        print(f"{r['level']:<7} {r['score']:>3}/100  {r['file']}")
        for f in r["findings"]:
            snippet = " ".join(f["hidden_text"].split())
            snippet = snippet if len(snippet) <= 90 else snippet[:87] + "..."
            print(f"          - {f['technique']} ({f['intent']}): \"{snippet}\"")
    ok = [r for r in reports if "error" not in r]
    print(f"\nScanned {len(ok)} document(s): "
          + ", ".join(f"{sum(r['level'] == lvl for r in ok)} {lvl}" for lvl in ("High", "Medium", "Low"))
          + (f"; {len(reports) - len(ok)} could not be read." if len(ok) != len(reports) else "."))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hiddenink", description="Find hidden AI-directed text in PDF/DOCX resumes.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("scan", help="scan resume files and/or folders")
    p.add_argument("paths", nargs="+", help="PDF/DOCX files or folders (searched recursively)")
    p.add_argument("--json", action="store_true", help="print a JSON report instead of a table")
    p.add_argument("-o", "--output", help="write the JSON report to this file")
    p.add_argument("--fail-on", choices=list(FAIL_ON), default="high",
                   help="exit 1 if any document is at or above this level (default: high)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # hidden text may hold characters a Windows console can't print
        sys.stdout.reconfigure(errors="replace")

    files = collect(args.paths)
    if not files:
        print("error: no PDF/DOCX files found", file=sys.stderr)
        return 2
    reports = [scan_file(f) for f in files]
    if args.json or args.output:
        text = json.dumps(reports, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(text + "\n", encoding="utf-8")
            print(f"Wrote {args.output}")
        else:
            print(text)
    if not args.json:
        _print_table(reports)

    if any(RANK.get(r.get("level"), -1) >= FAIL_ON[args.fail_on] for r in reports):
        return 1
    return 2 if any("error" in r for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
