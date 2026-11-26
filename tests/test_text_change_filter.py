from papagoi.core.screen_ocr import (
    extract_ocr_text,
    is_repeated_text,
    normalize_ocr_text,
)


def test_ocr_whitespace_changes_do_not_trigger_duplicate_translation() -> None:
    assert normalize_ocr_text("  Hello\n  world ") == "Hello world"
    assert is_repeated_text("Hello\nworld", " hello  world ")
    assert not is_repeated_text("hello world", "hello there")


def test_extract_ocr_text_groups_word_boxes_and_merges_wrapped_subtitle() -> None:
    def box(x1: float, y1: float, x2: float, y2: float):
        return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]

    detections = [
        [box(10, 10, 50, 34), "this", 0.99],
        [box(58, 11, 78, 34), "is", 0.99],
        [box(86, 10, 190, 35), "visualizing", 0.99],
        [box(198, 10, 232, 34), "the", 0.99],
        [box(240, 10, 340, 34), "worst-case", 0.99],
        [box(10, 44, 110, 68), "scenarios,", 0.99],
        [box(118, 44, 140, 68), "in", 0.99],
        [box(148, 44, 210, 68), "detail,", 0.99],
        [box(218, 44, 260, 68), "that", 0.99],
        [box(268, 44, 305, 68), "you", 0.99],
        [box(312, 44, 360, 68), "fear,", 0.99],
    ]
    assert (
        extract_ocr_text(detections)
        == "this is visualizing the worst-case scenarios, in detail, that you fear,"
    )


def test_extract_ocr_text_preserves_bullet_and_separated_lines() -> None:
    def box(x1: float, y1: float, x2: float, y2: float):
        return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]

    detections = [
        [box(10, 10, 150, 30), "First sentence.", 0.99],
        [box(10, 36, 150, 56), "+ New item", 0.99],
        [box(10, 62, 150, 82), "• Second item", 0.99],
    ]
    assert extract_ocr_text(detections) == "First sentence.\n+ New item\n• Second item"
