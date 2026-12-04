import csv
import json
from pathlib import Path

from run import evaluate_profile

WIDGETS = Path(__file__).resolve().parent.parent / "widgets"
PROFILE = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <http://example.org/> .
ex:S a sh:NodeShape ;
  sh:property [ sh:path ex:flag ; sh:datatype xsd:boolean ; sh:maxCount "1" ] ,
              [ sh:path ex:kind ; sh:in ( ex:a ex:b ) ; sh:maxCount "n" ] .
"""
LAYER = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/> .
ex:S sh:property [ sh:path ex:flag ; sh:minCount 1 ] .
"""


def test_evaluate_profile_writes_csv_and_summary(tmp_path):
    profile = tmp_path / "p.ttl"
    profile.write_text(PROFILE)
    layer = tmp_path / "layer.ttl"
    layer.write_text(LAYER)
    evaluate_profile(WIDGETS, [profile, layer], "toy", tmp_path, normalize=True)

    rows = list(csv.DictReader((tmp_path / "toy.csv").open()))
    assert len(rows) == 2
    by_path = {r["path"]: r for r in rows}
    assert by_path["http://example.org/kind"]["best_widget"] == "shui:EnumSelectEditor"
    assert by_path["http://example.org/kind"]["band"] == "native"
    assert by_path["http://example.org/flag"]["focus"] == "http://example.org/S"
    assert by_path["http://example.org/flag"]["best_widget"] == "shui:BooleanEditor"

    summary = json.loads((tmp_path / "summary.json").read_text())["toy"]
    assert summary["property_shapes"] == 2
    assert summary["profile"] == ["p.ttl", "layer.ttl"]
    assert summary["normalization"] == {"cast_min": 0, "cast_max": 1, "dropped_max_n": 1}
    assert sum(summary["bands"].values()) == 2
    assert summary["failed_shapes"] == []


def test_dangling_property_shapes_are_reported_not_scored(tmp_path):
    profile = tmp_path / "d.ttl"
    profile.write_text("""
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/> .
ex:S sh:property ex:missing , [ sh:path ex:a ; sh:minCount 1 ] .
""")
    entry = evaluate_profile(WIDGETS, [profile], "dangling", tmp_path)
    assert entry["property_shapes"] == 1
    assert entry["dangling_property_shapes"] == ["http://example.org/missing"]


def test_validation_errors_are_counted(tmp_path, monkeypatch):
    import shacl_ui_eval.scoring as scoring

    def broken(*args, **kwargs):
        raise ValueError("malformed")
    monkeypatch.setattr(scoring, "validate", broken)
    profile = tmp_path / "e.ttl"
    profile.write_text(PROFILE)
    entry = evaluate_profile(WIDGETS, [profile], "errors", tmp_path)
    assert entry["validation_errors"] > 0


def test_ill_typed_literals_are_counted(tmp_path):
    profile = tmp_path / "i.ttl"
    profile.write_text(PROFILE.replace('sh:maxCount "n"', 'sh:maxCount "n"^^xsd:integer'))
    entry = evaluate_profile(WIDGETS, [profile], "illtyped", tmp_path)
    assert entry["ill_typed_literals"] == 1


EXTRA = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix shui: <http://www.w3.org/ns/shacl-ui/> .
@prefix ex: <http://example.org/proposal#> .
ex:fallback a shui:WidgetScore ; shui:widget shui:TextFieldEditor ; shui:score 1 .
"""


def test_extra_scoring_files_are_added_to_the_scoring_graph(tmp_path):
    profile = tmp_path / "p.ttl"
    profile.write_text("""
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/> .
ex:S a sh:NodeShape ; sh:property [ sh:path ex:untyped ] .
""")
    extra = tmp_path / "extra.ttl"
    extra.write_text(EXTRA)
    base = evaluate_profile(WIDGETS, [profile], "base", tmp_path)
    proposed = evaluate_profile(WIDGETS, [profile], "proposed", tmp_path, extra_scoring=[extra])
    assert base["bands"]["none"] == 1
    assert proposed["bands"]["fallback"] == 1
    assert proposed["extra_scoring"] == ["extra.ttl"]


REPLACING = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix shui: <http://www.w3.org/ns/shacl-ui/> .
@prefix eval: <https://github.com/smessie/shacl-ui-evaluation#> .
# redefine a built-in score under the same IRI (no longer requires sh:nodeKind sh:IRI)
shui:autoCompleteEditorScore10 eval:replaces shui:autoCompleteEditorScore10 ;
    a shui:WidgetScore ; shui:widget shui:AutoCompleteEditor ; shui:score 10 ;
    shui:shapesGraphShape shui:hasClassConstraint .
# remove a built-in score without a successor
[] eval:replaces shui:instancesSelectEditorScore0 .
"""


def test_extra_scoring_files_can_replace_built_in_scores(tmp_path):
    profile = tmp_path / "p.ttl"
    profile.write_text("""
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/> .
ex:S a sh:NodeShape ; sh:property [ sh:path ex:link ; sh:class ex:C ] .
""")
    extra = tmp_path / "replacing.ttl"
    extra.write_text(REPLACING)
    evaluate_profile(WIDGETS, [profile], "replaced", tmp_path, extra_scoring=[extra])
    [row] = list(csv.DictReader((tmp_path / "replaced.csv").open()))
    assert row["best_widget"] == "shui:AutoCompleteEditor"
    assert row["best_score"] == "10"
    assert row["n_candidates"] == "1"  # InstancesSelectEditor at 0 is gone


def test_band_40_is_reported_separately(tmp_path):
    from run import BANDS
    from shacl_ui_eval.scoring import band
    assert band(40) == "enforcing"
    assert band(30) == "native"
    assert BANDS[0] == "enforcing"


def test_csv_rows_are_sorted_by_focus_and_path(tmp_path):
    # Blank property shapes are skolemized with random IRIs; the CSV must not depend on them.
    profile = tmp_path / "s.ttl"
    profile.write_text("""
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/> .
ex:B sh:targetClass ex:Y ; sh:property [ sh:path ex:p3 ] , [ sh:path ex:p1 ] , [ sh:path ex:p5 ] .
ex:A sh:targetClass ex:X ; sh:property [ sh:path ex:p4 ] , [ sh:path ex:p2 ] , [ sh:path ex:p6 ] .
""")
    evaluate_profile(WIDGETS, [profile], "sorted", tmp_path)
    rows = list(csv.DictReader((tmp_path / "sorted.csv").open()))
    keys = [(r["focus"], r["path"]) for r in rows]
    assert len(keys) == 6
    assert keys == sorted(keys)
