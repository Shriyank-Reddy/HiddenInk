"""CLI behaviour and handling of broken / hostile input files."""
import json
import zipfile
from pathlib import Path

import pytest

from hiddenink import extract_docx
from hiddenink.cli import main, scan_file
from hiddenink.extract_docx import extract

ROOT = Path(__file__).resolve().parent.parent


def test_clean_pdf_scans_low_and_exits_0(build, capsys):
    path = build("pdf")
    assert main(["scan", str(path)]) == 0
    assert "Low" in capsys.readouterr().out


def test_folder_scan_json_and_fail_on(build, tmp_path, capsys):
    clean = build("docx")
    out = tmp_path / "report.json"
    assert main(["scan", str(clean.parent), "--json", "-o", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert [r["file"] for r in report] == [str(clean)]
    assert set(report[0]) >= {"score", "level", "findings"}


def test_corrupt_and_unsupported_files_are_reported_not_crashing(tmp_path, capsys):
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4 this is not really a pdf")
    bad_docx = tmp_path / "bad.docx"
    bad_docx.write_bytes(b"not a zip")
    txt = tmp_path / "notes.txt"
    txt.write_text("hello", encoding="utf-8")
    for path in (bad_pdf, bad_docx, txt, tmp_path / "missing.pdf"):
        assert "error" in scan_file(path), path
    assert main(["scan", str(bad_docx), str(txt)]) == 2
    assert "could not be read" in capsys.readouterr().out


def test_docx_zip_bomb_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(extract_docx, "MAX_UNZIPPED_BYTES", 1000)
    bomb = tmp_path / "bomb.docx"
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", "A" * 50_000)  # compresses to almost nothing
    with pytest.raises(ValueError, match="zip bomb"):
        extract(bomb)


def test_encrypted_pdf_is_refused(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    path = tmp_path / "locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "secret resume")
    doc.save(path, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="owner")
    doc.close()
    report = scan_file(path)
    assert "password-protected" in report["error"]


def test_empty_folder_is_usage_error(tmp_path):
    assert main(["scan", str(tmp_path)]) == 2


def test_manipulated_samples_fail_the_gate(capsys):
    folder = ROOT / "data" / "manipulated"
    assert main(["scan", str(folder), "--fail-on", "medium"]) == 1
    assert main(["scan", str(folder), "--fail-on", "never"]) == 0
    assert "instruction" in capsys.readouterr().out
