from pathlib import Path

from collect_facts import count_meetings, count_widgets, first_meeting

WIDGETS = Path(__file__).resolve().parent.parent / "widgets"


def test_widget_counts_at_freeze_commit():
    counts = count_widgets(WIDGETS)
    assert counts["widgets_editors"] == 16
    assert counts["widgets_viewers"] == 10
    assert counts["widget_scores"] == 45
    assert counts["accept_matchers"] == 22
    assert counts["matcher_shapes"] == 34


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


def test_eval_facts_generated_from_summary():
    from collect_facts import eval_facts
    summary = {"dcat-ap-x": {"property_shapes": 3, "bands": {"constraint": 1, "none": 2},
                             "normalization": {"dropped_max_n": 4}}}
    assert eval_facts(summary) == {"dcat-ap-x": {"property_ui_components": 3, "constraint": 1,
                                                 "none": 2, "dropped_max_n": 4}}


def test_search_query_is_bounded_by_freeze_date():
    from collect_facts import search_query
    assert search_query("label:UI is:issue", "2026-11-27") == \
        "repo:w3c/data-shapes label:UI is:issue created:<=2026-11-27"


def test_bots_are_not_participants():
    from collect_facts import is_bot
    assert is_bot("dependabot[bot]")
    assert is_bot("Copilot")
    assert is_bot("copilot-pull-request-reviewer")
    assert not is_bot("smessie")
