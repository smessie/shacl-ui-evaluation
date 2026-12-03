"""Score function with a focus node (an existing value), as in an edit form.

The matcher function then also validates the value node against the
shui:dataGraphShape in the data graph, and the accept function applies its
data-graph checks too.
"""
from pathlib import Path

import pytest
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import XSD

from shacl_ui_eval.scoring import candidates, load_scoring_graph, prepare_shapes, property_shapes

SHUI = Namespace("http://www.w3.org/ns/shacl-ui/")
EX = Namespace("http://example.org/")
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


def run(scoring, property_body: str, value, data: Graph | None = None, mode: str = "editor"):
    shapes = prepare_shapes(Graph().parse(
        data=PREFIXES + f"ex:S a sh:NodeShape ; sh:property [ sh:path ex:p ; {property_body} ] .",
        format="turtle",
    ))
    [prop] = property_shapes(shapes)
    return candidates(prop, shapes, scoring, value=value, data=data or Graph(), mode=mode)


def test_string_value_gets_text_field_at_30(scoring):
    result = run(scoring, "sh:datatype xsd:string", Literal("x"))
    assert result[0] == (SHUI.TextFieldEditor, 30)


def test_data_graph_shape_rules_out_score_for_a_non_conforming_value(scoring):
    # shui:iriEditorScore20 requires shui:isIRI on the value
    result = dict(run(scoring, "sh:nodeKind sh:IRI", Literal("x")))
    assert SHUI.IRIEditor not in result


def test_data_graph_only_score_matches_with_a_value(scoring):
    # shui:blankNodeEditorScore1 has only shui:dataGraphShape shui:isBlankNode
    assert (SHUI.BlankNodeEditor, 1) in run(scoring, "sh:nodeKind sh:BlankNodeOrIRI", BNode())


def test_accept_matcher_rejects_a_value_it_cannot_handle(scoring):
    # the IRIEditor's accept matcher requires an IRI value
    result = dict(run(scoring, "sh:nodeKind sh:BlankNodeOrIRI", BNode()))
    assert SHUI.IRIEditor not in result


def test_iri_value_without_constraints_ties_details_and_iri_editor_at_zero(scoring):
    # built-in widgets at the freeze: the tie is broken by widget IRI, so the nested form wins
    result = run(scoring, "sh:name 'x'", EX.a)
    assert result[:2] == [(SHUI.DetailsEditor, 0), (SHUI.IRIEditor, 0)]


def test_in_constraint_ties_with_text_field_for_a_string_value(scoring):
    # shui:enumSelectEditorScore30 (shapes graph only) and shui:textFieldEditorScore30 (value is a string)
    result = run(scoring, 'sh:in ( "a" "b" )', Literal("a"))
    assert result[:2] == [(SHUI.EnumSelectEditor, 30), (SHUI.TextFieldEditor, 30)]


def test_value_without_focus_node_behaves_as_before(scoring):
    shapes = prepare_shapes(Graph().parse(
        data=PREFIXES + "ex:S sh:property [ sh:path ex:p ; sh:nodeKind sh:BlankNodeOrIRI ] .", format="turtle"))
    [prop] = property_shapes(shapes)
    assert candidates(prop, shapes, scoring) == []


def test_typed_literal_value_selects_by_its_datatype(scoring):
    result = run(scoring, "sh:datatype xsd:date", Literal("2026-12-03", datatype=XSD.date))
    assert result[0][0] == SHUI.DatePickerEditor


def test_view_mode_selects_only_viewers(scoring):
    result = run(scoring, "sh:name 'x'", EX.a, mode="viewer")
    assert result[0] == (SHUI.LabelViewer, 10)
    assert all(str(widget).endswith("Viewer") for widget, _ in result)
