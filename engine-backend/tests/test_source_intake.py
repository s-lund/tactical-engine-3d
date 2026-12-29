"""Source evidence must survive extraction without silently certifying maps or rules."""

from hashlib import sha256
import importlib.util
from pathlib import Path
import subprocess

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from adventure.source_intake import check_output, inventory_sources, write_output


def test_plain_document_determinism_anchors_and_stale_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    body = "# Unseen place\r\nA sealed door.\r\n0302 A false rumor.\r\n"
    (source / "ordinary.md").write_bytes(body.encode())
    (source / "map.png").write_bytes(b"image placeholder")
    inventory, payloads = inventory_sources(source)
    assert inventory == inventory_sources(source)[0]
    assert payloads == inventory_sources(source)[1]
    document = next(d for d in inventory.documents if d.path == "ordinary.md")
    assert document.sha256 == sha256(body.encode()).hexdigest()
    assert document.status == "text_extracted"
    assert document.units[0].line_start == 1
    assert document.units[0].line_end == 3
    assert payloads[document.text_file].decode() == body.replace("\r\n", "\n")
    image = next(d for d in inventory.documents if d.path == "map.png")
    assert image.status == "review_required" and image.text_file is None
    output = tmp_path / "intake"
    write_output(source, output, payloads)
    assert check_output(output, payloads) == []
    (source / "ordinary.md").write_text("Changed source", encoding="utf-8")
    changed, new_payloads = inventory_sources(source)
    assert changed.documents[1].id == document.id  # stable path identity, new digest
    assert set(check_output(output, new_payloads)) == {"sources.json", "extracted/ordinary.md.txt"}


def test_rtf_literals_escapes_unicode_and_table_rows(tmp_path):
    # Literal ANSI smart apostrophe, escaped accent, Unicode em dash, hidden metadata.
    raw = b"{\\rtf1\\ansi\\ansicpg1252{\\fonttbl{\\f0 Arial;}}Scholar\x92s Inn\\par Caf\\'e9 \\u8212? ruins\\par 1\\cell A false rumor\\cell\\row}"
    (tmp_path / "source.rtf").write_bytes(raw)
    inventory, payloads = inventory_sources(tmp_path)
    text = payloads[inventory.documents[0].text_file].decode()
    assert "Scholar’s Inn\nCafé — ruins" in text
    assert "1|A false rumor|" in text
    assert "Arial" not in text and "\x92" not in text
    assert inventory.documents[0].status == "review_required"


def test_pdf_page_anchors_do_not_hide_blank_or_map_number_pages(tmp_path):
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    page = writer.add_blank_page(width=200, height=200)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"):
        DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 100 Td (14) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(tmp_path / "source.pdf")
    inventory, payloads = inventory_sources(tmp_path)
    document = inventory.documents[0]
    assert [u.page for u in document.units] == [1, 2]
    assert any(i.code == "no_text" and i.page == 1 for i in document.issues)
    assert any(i.code == "sparse_text" and i.page == 2 for i in document.issues)
    lines = payloads[document.text_file].decode().splitlines(keepends=True)
    for unit in document.units:
        content = "".join(lines[unit.line_start - 1:unit.line_end]).encode()
        assert sha256(content).hexdigest() == unit.text_sha256


def test_bad_and_unsupported_sources_remain_visible(tmp_path):
    (tmp_path / "bad.pdf").write_bytes(b"not a PDF")
    (tmp_path / "bad.rtf").write_bytes(b"{\\rtf1 missing final brace")
    (tmp_path / "bad.md").write_bytes(b"\xffinvalid UTF8")
    (tmp_path / "notes.bin").write_bytes(b"unread format")
    inventory, _ = inventory_sources(tmp_path)
    assert {d.path: d.status for d in inventory.documents} == {
        "bad.md": "error", "bad.pdf": "error", "bad.rtf": "error", "notes.bin": "unsupported"}
    assert all(d.issues for d in inventory.documents)


def test_git_ignored_local_files_are_not_part_of_the_source(tmp_path):
    script = Path(__file__).resolve().parents[2] / "scripts/intake_source.py"
    spec = importlib.util.spec_from_file_location("intake_source", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path / "source"
    (source / "local only").mkdir(parents=True)
    (source / "story.txt").write_text("Reviewed.", encoding="utf-8")
    (source / "new.txt").write_text("Not yet added, must stay visible.", encoding="utf-8")
    (source / "local only/unclear rights.txt").write_text("Not reviewed.", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("/source/local only/\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    skipped = module.git_ignored(source)
    assert skipped == {"local only/unclear rights.txt"}
    inventory, payloads = inventory_sources(source, skipped)
    assert [d.path for d in inventory.documents] == ["new.txt", "story.txt"]
    assert not any("unclear" in name for name in payloads)


def test_output_cannot_be_reimported_or_escape(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "story.txt").write_text("Keep the original.", encoding="utf-8")
    _, payloads = inventory_sources(source)
    with pytest.raises(ValueError, match="outside the source"):
        write_output(source, source / "generated", payloads)
    with pytest.raises(ValueError, match="leaves output"):
        write_output(source, tmp_path / "out", {"../source/story.txt": b"overwrite"})
    assert (source / "story.txt").read_text() == "Keep the original."


def test_check_reports_orphaned_extractions_without_deleting_them(tmp_path):
    (tmp_path / "extracted").mkdir()
    old = tmp_path / "extracted/removed.txt"
    old.write_text("Old evidence", encoding="utf-8")
    assert check_output(tmp_path, {}) == ["extracted/removed.txt"]
    assert old.read_text() == "Old evidence"
