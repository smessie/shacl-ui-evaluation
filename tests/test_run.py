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
    assert by_path["http://example.org/flag"]["node_shape"] == "http://example.org/S"
    assert by_path["http://example.org/flag"]["best_widget"] == "shui:BooleanEditor"

    summary = json.loads((tmp_path / "summary.json").read_text())["toy"]
    assert summary["property_shapes"] == 2
    assert summary["profile"] == ["p.ttl", "layer.ttl"]
    assert summary["normalization"] == {"cast_min": 0, "cast_max": 1, "dropped_max_n": 1}
    assert sum(summary["bands"].values()) == 2
    assert summary["failed_shapes"] == []
