from papagoi.core.screen_ocr import is_repeated_text, normalize_ocr_text


def test_ocr_whitespace_changes_do_not_trigger_duplicate_translation() -> None:
    assert normalize_ocr_text("  Hello\n  world ") == "Hello world"
    assert is_repeated_text("Hello\nworld", " hello  world ")
    assert not is_repeated_text("hello world", "hello there")
