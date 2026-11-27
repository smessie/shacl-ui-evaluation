from rdflib import Graph, Literal
from rdflib.namespace import SH, XSD

from shacl_ui_eval.normalize import normalize_counts

PREFIXES = "@prefix sh: <http://www.w3.org/ns/shacl#> .\n@prefix ex: <http://example.org/> .\n"


def graph(body: str) -> Graph:
    return Graph().parse(data=PREFIXES + body, format="turtle")


def test_casts_string_counts():
    g, report = normalize_counts(graph('ex:p sh:path ex:x ; sh:minCount "1" .'))
    assert set(g.objects(None, SH.minCount)) == {Literal(1, datatype=XSD.integer)}
    assert report["cast_min"] == 1


def test_drops_max_n():
    g, report = normalize_counts(graph('ex:p sh:path ex:x ; sh:maxCount "n" .'))
    assert list(g.objects(None, SH.maxCount)) == []
    assert report["dropped_max_n"] == 1


def test_leaves_valid_counts():
    g, report = normalize_counts(graph("ex:p sh:path ex:x ; sh:maxCount 1 ."))
    assert set(g.objects(None, SH.maxCount)) == {Literal(1, datatype=XSD.integer)}
    assert report == {"cast_min": 0, "cast_max": 0, "dropped_max_n": 0}


def test_drops_ill_typed_integer_n():
    body = '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\nex:p sh:path ex:x ; sh:maxCount "n"^^xsd:integer .'
    g, report = normalize_counts(graph(body))
    assert list(g.objects(None, SH.maxCount)) == []
    assert report["dropped_max_n"] == 1
