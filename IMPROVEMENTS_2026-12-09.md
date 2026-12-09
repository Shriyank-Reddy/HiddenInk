# Improvements: 2026-12-09 (branch `auto-improve-2026-12-09`)

Tests: 32 → **39**, all passing locally and in the new GitHub Actions CI (Python 3.11-3.13, ruff clean).

## Security / robustness (uploaded resumes are untrusted input)
- PDFs are now closed after reading (resource leak).
- Corrupt PDFs/DOCX give a clear error instead of a crash.
- **Password-protected PDFs** are refused with an explanation. Before, their text could not be read, so they would silently score "Low", which is a bypass.
- **DOCX zip bombs** (more than 100 MB uncompressed) are refused before parsing.
- `.gitattributes` marks PDF/DOCX/PNG as binary. Git had been treating the generated PDFs as text, so `core.autocrlf` could corrupt them on Windows checkouts.

## Features
- New `hiddenink` CLI (`hiddenink scan <files|folders>`): recursive folder scan, table or JSON output, `-o report.json`, `--fail-on medium|high|never`, and per-file errors that don't stop the batch. Implements the README's "batch scanning/CLI report export" future item.
- `pyproject.toml` (installable package, console script, ruff config, optional `app`/`dev` extras).

## Detection (v2), following the repo's own held-out protocol
- The README's #1 future improvement: the tiny-font limit was raised from 2 pt to **4 pt**, fixing the two held-out misses (2.5-3 pt text). Because that change was made while looking at the first held-out set, that set is now labelled a development set.
- A **fresh held-out set** (`scripts/make_heldout_v2.py`, 14 resumes) was written after the freeze, committed, then evaluated once. It probes the new limit from both sides and adds new wording, colors, positions and characters.
- **Honest result:** precision **1.00**, recall **0.75**, FPR **0.00**. The misses: 4.5 pt text (just above the limit), and a hidden instruction that the small intent classifier rated as ordinary text, so it scored Low. Both are documented and not fixed.

## Docs
- README: CI badge, CLI section with real output, hostile-input handling, updated results table and honest reading. CLAUDE.md updated.

## Not done / known issues
- `results/comparison.png` still compares main vs the first held-out set only. The fresh-set numbers are in the README table and `results/heldout2_results.json`.
- Streamlit app not run.

## Top 3 next steps
1. Judge font size relative to the document's own body-text size instead of a fixed point limit, then validate on a new fresh set.
2. Reconsider scoring: hidden full sentences with "other" intent currently score Low (15/100). At least Medium would have caught the fresh-set miss. Decide this before looking at more data.
3. Add a rendered-page OCR diff (render the page and compare visible text with extracted text) to catch techniques without a dedicated check, such as text behind images.
