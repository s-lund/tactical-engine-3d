from hashlib import sha256

from adventure.source_intake import inventory_sources, write_output
from adventure.source_review import SourceReview, validate_review


def evidence(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "ordinary.md").write_text("A door.\nAn unopened chest.\n", encoding="utf-8")
    inventory, payloads = inventory_sources(source)
    output = tmp_path / "output"
    write_output(source, output, payloads)
    document = inventory.documents[0]
    review = SourceReview.model_validate({
        "campaign_id": "unseen", "reviewer": "Test author",
        "expected_counts": {"locale": 1},
        "documents": [{"document": document.path, "source_sha256": document.sha256,
                       "role": "primary_text", "review": "Read the source"}],
        "entries": [{"id": "locale.door", "kind": "locale", "title": "Door", "stage": "opening",
                     "source": {"document": document.path, "source_sha256": document.sha256,
                                "line_start": 1, "line_end": 1,
                                "excerpt_sha256": sha256(b"A door.\n").hexdigest()}}],
    })
    return inventory, output, review


def test_valid_reference_and_stale_excerpt(tmp_path):
    inventory, output, review = evidence(tmp_path)
    assert validate_review(review, inventory, output) == []
    (output / inventory.documents[0].text_file).write_text("A locked door.\nA chest.\n")
    assert any("excerpt changed" in e for e in validate_review(review, inventory, output))


def test_omission_duplicates_and_invalid_span_are_reported(tmp_path):
    inventory, output, review = evidence(tmp_path)
    review.entries.append(review.entries[0].model_copy(deep=True))
    review.documents.clear()
    review.entries[1].source.line_end = 99
    errors = validate_review(review, inventory, output)
    assert any("exactly once" in e for e in errors)
    assert "Duplicate coverage IDs" in errors
    assert any("counts differ" in e for e in errors)
    assert any("invalid source line" in e for e in errors)


def test_new_source_hash_requires_review_even_if_excerpt_unchanged(tmp_path):
    inventory, output, review = evidence(tmp_path)
    inventory.documents[0].sha256 = "changed elsewhere in source"
    errors = validate_review(review, inventory, output)
    assert any("Stale document review" in e for e in errors)
    assert any("source digest changed" in e for e in errors)


def test_lf_anchors_do_not_split_formfeeds(tmp_path):
    inventory, output, review = evidence(tmp_path)
    content = "A door.\fSame source line.\nAn unopened chest.\n"
    (output / inventory.documents[0].text_file).write_bytes(content.encode())
    review.entries[0].source.excerpt_sha256 = sha256(b"A door.\fSame source line.\n").hexdigest()
    assert validate_review(review, inventory, output) == []
