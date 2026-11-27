from pathlib import Path

from collect_facts import count_meetings, count_widgets, first_meeting

WIDGETS = Path(__file__).resolve().parent.parent / "widgets"


def test_widget_counts_at_freeze_commit():
    counts = count_widgets(WIDGETS)
    assert counts["widgets_editors"] == 16
    assert counts["widgets_viewers"] == 10
    assert counts["widget_scores"] == 71
    assert counts["accept_matchers"] == 4
    assert counts["matcher_shapes"] == 60


def test_meeting_count_ignores_notes_and_template():
    names = [
        "ui-tf/meetings/2025-08-19.md",
        "ui-tf/meetings/2026-08-13.md",
        "ui-tf/meetings/2026-08-13-note.md",
        "ui-tf/meetings/template.md",
    ]
    assert count_meetings(names) == 2


def test_first_meeting_is_earliest_date():
    names = ["ui-tf/meetings/2026-01-06.md", "ui-tf/meetings/2025-08-19.md"]
    assert first_meeting(names) == "2025-08-19"
