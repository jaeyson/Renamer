import pytest

from project import (
    apply_find_replace,
    apply_regex,
    apply_auto_number,
    validate_new_names,
    RenameCollisionError,
    InvalidFilenameError,
)


def test_apply_find_replace():
    assert apply_find_replace("IMG_001.jpg", "IMG", "vacation") == "vacation_001.jpg"
    # no match: filename returned unchanged
    assert apply_find_replace("report.docx", "IMG", "vacation") == "report.docx"
    assert apply_find_replace("draft_final_v2.txt", "_final", "") == "draft_v2.txt"


def test_apply_regex():
    assert (
        apply_regex("2026-07-27.txt", r"^(\d{4})-(\d{2})-(\d{2})", "{2}-{1}-{0}")
        == "27-07-2026.txt"
    )
    # no match: filename returned unchanged
    assert (
        apply_regex("notes.txt", r"^(\d{4})-(\d{2})-(\d{2})", "{2}-{1}-{0}")
        == "notes.txt"
    )
    assert (
        apply_regex("invoice_9981.pdf", r"invoice_(\d+)", "inv-{0}") == "inv-9981.pdf"
    )


def test_apply_auto_number():
    assert apply_auto_number("anything.jpg", "photo_{n:03d}", 1) == "photo_001.jpg"
    assert apply_auto_number("anything.jpg", "photo_{n:03d}", 42) == "photo_042.jpg"
    # extension is preserved regardless of original stem
    assert apply_auto_number("randomname.png", "img_{n}", 7) == "img_7.png"


def test_validate_new_names():
    # no collisions, no illegal characters, should not raise
    validate_new_names({"a.txt": "x.txt", "b.txt": "y.txt"})

    # collision: two files mapping to the same new name
    with pytest.raises(RenameCollisionError):
        validate_new_names({"a.txt": "same.txt", "b.txt": "same.txt"})

    # illegal character in generated name
    with pytest.raises(InvalidFilenameError):
        validate_new_names({"a.txt": "bad:name.txt"})
