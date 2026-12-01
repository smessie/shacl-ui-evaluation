from pathlib import Path

import pytest
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import SH

from shacl_ui_eval.scoring import band, candidates, load_scoring_graph, prepare_shapes, property_shapes

SHUI = Namespace("http://www.w3.org/ns/shacl-ui/")
WIDGETS = Path(__file__).resolve().parent.parent / "widgets"
PREFIXES = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix shui: <http://www.w3.org/ns/shacl-ui/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <http://example.org/> .
"""


@pytest.fixture(scope="module")
def scoring():
    return load_scoring_graph(WIDGETS)


def run(scoring, property_body: str):
    shapes = prepare_shapes(Graph().parse(
        data=PREFIXES + f"ex:S a sh:NodeShape ; sh:property [ sh:path ex:p ; {property_body} ] .",
        format="turtle",
    ))
    [prop] = property_shapes(shapes)
    return candidates(prop, shapes, scoring)


def test_scoring_graph_has_no_targets(scoring):
    for target in (SH.targetClass, SH.targetNode, SH.targetSubjectsOf, SH.targetObjectsOf):
        assert list(scoring.triples((None, target, None))) == []


def test_in_constraint_gives_enum_select_30(scoring):
    assert (SHUI.EnumSelectEditor, 30) in run(scoring, "sh:in ( ex:a ex:b )")


def test_boolean_datatype_gives_boolean_10(scoring):
    assert (SHUI.BooleanEditor, 10) in run(scoring, "sh:datatype xsd:boolean")


def test_single_line_false_rejects_text_field(scoring):
    widgets = [w for w, _ in run(scoring, "sh:datatype xsd:string ; sh:singleLine false")]
    assert SHUI.TextFieldEditor not in widgets


def test_declared_editor_is_pinned_outside_scoring(scoring):
    # Since PR #1408, shui:editor pins a widget; no widget score refers to it.
    assert all(score < 40 for _, score in run(scoring, "shui:editor shui:TextFieldEditor"))


def test_accept_matcher_with_only_data_graph_shape_accepts_without_focus_node(scoring):
    # shui:booleanEditorAcceptMatcher only has a shui:dataGraphShape (shui:isBoolean)
    assert (SHUI.BooleanEditor, 10) in run(scoring, "sh:datatype xsd:boolean")


def test_data_graph_only_score_never_matches_without_focus_node(scoring):
    # shui:textFieldEditorScore30 only has a shui:dataGraphShape (shui:isString)
    assert (SHUI.TextFieldEditor, 30) not in run(scoring, "sh:datatype xsd:string")


def test_ties_sorted_by_iri(scoring):
    result = run(scoring, "sh:datatype xsd:string")
    for (w1, s1), (w2, s2) in zip(result, result[1:]):
        assert s1 > s2 or (s1 == s2 and str(w1) < str(w2))


def test_one_entry_per_widget(scoring):
    widgets = [w for w, _ in run(scoring, "sh:in ( ex:a ex:b )")]
    assert len(widgets) == len(set(widgets))


def test_band_edges():
    assert band(30) == "native"
    assert band(20) == "strong"
    assert band(10) == "constraint"
    assert band(1) == "fallback"
    assert band(0) == "discouraged"
    assert band(None) == "none"


def test_blank_property_shapes_become_iris():
    g = Graph().parse(data=PREFIXES + "ex:S sh:property [ sh:path ex:a ], [ sh:path ex:b ] .", format="turtle")
    props = property_shapes(prepare_shapes(g))
    assert len(props) == 2
    assert all(isinstance(p, URIRef) for p in props)


def test_layers_with_same_node_shape_and_path_are_merged(scoring):
    from shacl_ui_eval.scoring import aggregate_property_shapes
    layered = Graph().parse(data=PREFIXES + """
        ex:S sh:property [ sh:path ex:kind ; sh:maxCount 1 ] .
        ex:S sh:property [ sh:path ex:kind ; sh:in ( ex:a ex:b ) ] .
        ex:S sh:property [ sh:path ex:other ; sh:datatype xsd:boolean ] .
    """, format="turtle")
    shapes = prepare_shapes(aggregate_property_shapes(layered))
    props = property_shapes(shapes)
    assert len(props) == 2
    kind = next(p for p in props if (p, SH.path, URIRef("http://example.org/kind")) in shapes)
    assert (SHUI.EnumSelectEditor, 30) in candidates(kind, shapes, scoring)


def test_node_shapes_with_the_same_target_class_and_path_are_merged(scoring):
    # A layered profile (e.g. DCAT-AP-NL on top of DCAT-AP) uses its own node shape
    # for the same class; both apply to the same focus node.
    from shacl_ui_eval.scoring import aggregate_property_shapes
    layered = Graph().parse(data=PREFIXES + """
        ex:Base sh:targetClass ex:C ; sh:property [ sh:path ex:kind ; sh:in ( ex:a ex:b ) ] .
        ex:Layer sh:targetClass ex:C ; sh:property [ sh:path ex:kind ; sh:minCount 1 ] .
    """, format="turtle")
    shapes = prepare_shapes(aggregate_property_shapes(layered))
    [kind] = property_shapes(shapes)
    assert (URIRef("http://example.org/C"), SH.property, kind) in shapes
    assert (kind, SH.minCount, None) in shapes
    assert (SHUI.EnumSelectEditor, 30) in candidates(kind, shapes, scoring)


def test_node_shape_with_two_target_classes_gives_a_component_per_class():
    from shacl_ui_eval.scoring import aggregate_property_shapes
    shapes = prepare_shapes(aggregate_property_shapes(Graph().parse(data=PREFIXES + """
        ex:S sh:targetClass ex:C, ex:D ; sh:property [ sh:path ex:p ; sh:datatype xsd:string ] .
    """, format="turtle")))
    props = property_shapes(shapes)
    assert len(props) == 2
    assert {shapes.value(predicate=SH.property, object=p) for p in props} == {
        URIRef("http://example.org/C"), URIRef("http://example.org/D")}


def test_dangling_property_shape_stays_on_its_node_shape():
    from shacl_ui_eval.scoring import aggregate_property_shapes
    shapes = aggregate_property_shapes(Graph().parse(data=PREFIXES + """
        ex:S sh:targetClass ex:C ; sh:property ex:missing, [ sh:path ex:p ] .
    """, format="turtle"))
    assert (URIRef("http://example.org/S"), SH.property, URIRef("http://example.org/missing")) in shapes
