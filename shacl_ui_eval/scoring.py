"""SHACL UI score function.

Implements the Validation, Matcher, Accept and Score functions of the SHACL 1.2
UI specification (section "Scoring System", frozen commit in freeze.md).
Without a focus node (widget selection for a new, empty form), only
shui:shapesGraphShape matchers are evaluated, against the property shape in
the shapes graph; a matcher with a shui:dataGraphShape and no
shui:shapesGraphShape never matches. With a focus node (an existing value),
the value is also validated against the shui:dataGraphShape in the data graph.
"""

import logging
from pathlib import Path

from pyshacl import validate
from rdflib import BNode, Graph, Namespace, URIRef
from rdflib.namespace import RDF, SH
from rdflib.term import Node

SHUI = Namespace("http://www.w3.org/ns/shacl-ui/")
EVAL = Namespace("https://github.com/smessie/shacl-ui-evaluation#")
log = logging.getLogger(__name__)
WIDGET_KINDS = {
    "editor": (SHUI.SingleEditor, SHUI.MultiEditor),
    "viewer": (SHUI.SingleViewer, SHUI.MultiViewer),
}


def load_scoring_graph(widgets_dir: Path) -> Graph:
    g = Graph()
    for path in sorted(Path(widgets_dir).rglob("*.ttl")):
        if path.name != "score-validator.ttl":
            g.parse(path)
    return g


def add_scoring_file(scoring: Graph, path: Path) -> Graph:
    """Add a file of widget matchers to the scoring graph.

    `X eval:replaces Y` first removes the built-in matcher Y (all its triples);
    X may be Y itself (redefinition) or a blank node (removal without successor).
    """
    extra = Graph().parse(path)
    for old in set(extra.objects(None, EVAL.replaces)):
        scoring.remove((old, None, None))
    for triple in extra:
        if triple[1] != EVAL.replaces:
            scoring.add(triple)
    return scoring


def _focus_keys(shapes: Graph, node_shape: Node) -> list[Node]:
    """The target classes of a node shape, or the node shape itself if it has none."""
    return sorted(shapes.objects(node_shape, SH.targetClass), key=str) or [node_shape]


def aggregate_property_shapes(shapes: Graph) -> Graph:
    """Merge the property shapes that apply to the same focus node with the same (IRI) path.

    Mirrors the Property UI Component of the rendering model, which combines
    the property shapes that share a focus node and a property path. Without a
    data graph, the focus node is approximated by the target class of the node
    shape, so that layered profiles with their own node shapes for the same class
    (e.g. DCAT-AP-NL on top of DCAT-AP) are scored as a whole. A node shape
    without sh:targetClass is its own key. The merged property shape is attached
    to that key. Property shapes without an IRI path are left as they are.
    """
    groups: dict[tuple[Node, Node], list[tuple[Node, Node]]] = {}
    for parent, prop in shapes.subject_objects(SH.property):
        path = shapes.value(prop, SH.path)
        if isinstance(path, URIRef):
            for focus in _focus_keys(shapes, parent):
                groups.setdefault((focus, path), []).append((parent, prop))
    out = Graph()
    out += shapes
    moved: set[tuple[Node, Node]] = set()
    for (focus, _), members in groups.items():
        if len(members) == 1 and members[0][0] == focus:
            continue
        merged = BNode()
        out.add((focus, SH.property, merged))
        for parent, prop in members:
            for p, o in shapes.predicate_objects(prop):
                out.add((merged, p, o))
            moved.add((parent, prop))
    for parent, prop in moved:
        out.remove((parent, SH.property, prop))
    for _, prop in moved:
        if (None, SH.property, prop) not in out:
            out.remove((prop, None, None))
    return out


def prepare_shapes(shapes: Graph) -> Graph:
    """Skolemize blank nodes so property shapes can be passed to pyshacl as focus nodes."""
    return shapes.skolemize()


def property_shapes(shapes: Graph) -> list[Node]:
    return sorted(set(shapes.objects(None, SH.property)), key=str)


class _Validator:
    """Validation function.

    Each matcher shape is validated once against all property shapes of the
    shapes graph, by temporarily giving it an sh:targetNode per property shape.
    (pyshacl's focus_nodes/use_shapes options give wrong results for sh:not.)
    """

    def __init__(self, shapes: Graph, scoring: Graph):
        self.shapes = shapes
        self.scoring = scoring
        self.nodes = set(property_shapes(shapes))
        self.failing: dict[Node, set[Node]] = {}
        self.errors = 0

    def conforms(self, focus: Node, shape: Node) -> bool:
        if (focus, None, None) not in self.shapes:
            return False
        if focus not in self.nodes:
            self.nodes.add(focus)
            self.failing.clear()
        if shape not in self.failing:
            self.failing[shape] = self._failing_nodes(shape)
        return focus not in self.failing[shape]

    def _failing_nodes(self, shape: Node) -> set[Node]:
        shapes_graph = Graph()
        shapes_graph += self.scoring
        for node in self.nodes:
            shapes_graph.add((shape, SH.targetNode, node))
        try:
            _, report, _ = validate(self.shapes, shacl_graph=shapes_graph, inplace=True)
        except Exception as error:  # malformed shapes: warn and treat as not conforming
            log.warning("validation against %s failed: %s", shape, error)
            self.errors += 1
            return set(self.nodes)
        return {
            report.value(result, SH.focusNode)
            for result in report.subjects(RDF.type, SH.ValidationResult)
            if report.value(result, SH.resultSeverity) == SH.Violation
        }


class _ValueValidator:
    """Validation function for a focus node (the value) against a data-graph shape."""

    def __init__(self, value: Node, data: Graph, scoring: Graph):
        self.value, self.data, self.scoring = value, data, scoring
        self.results: dict[Node, bool] = {}

    def conforms(self, shape: Node) -> bool:
        if shape not in self.results:
            shapes_graph = Graph()
            shapes_graph += self.scoring
            shapes_graph.add((shape, SH.targetNode, self.value))
            data = Graph()
            data += self.data
            conforms, _, _ = validate(data, shacl_graph=shapes_graph)
            self.results[shape] = bool(conforms)
        return self.results[shape]


def _matches(matcher: Node, prop_shape: Node, validator: _Validator,
             value: "_ValueValidator | None" = None) -> bool:
    scoring = validator.scoring
    shapes_shapes = list(scoring.objects(matcher, SHUI.shapesGraphShape))
    data_shapes = list(scoring.objects(matcher, SHUI.dataGraphShape))
    if value is None and data_shapes and not shapes_shapes:
        return False
    if not all(validator.conforms(prop_shape, s) for s in shapes_shapes):
        return False
    if value is None:
        return True
    return all(value.conforms(s) for s in data_shapes)


def _accepted(widget: Node, prop_shape: Node, validator: _Validator,
              value: "_ValueValidator | None" = None) -> bool:
    matchers = [m for m in validator.scoring.subjects(SHUI.widget, widget)
                if (m, RDF.type, SHUI.WidgetAcceptMatcher) in validator.scoring]
    # Accept function without a focus node: a matcher without a shui:shapesGraphShape accepts.
    return all(
        (value is None and (m, SHUI.shapesGraphShape, None) not in validator.scoring)
        or _matches(m, prop_shape, validator, value)
        for m in matchers
    )


def data_only_scores(scoring: Graph) -> int:
    return sum(
        1 for s in set(scoring.subjects(RDF.type, SHUI.WidgetScore))
        if (s, SHUI.dataGraphShape, None) in scoring and (s, SHUI.shapesGraphShape, None) not in scoring
    )


def candidates(prop_shape: Node, shapes: Graph, scoring: Graph,
               validator: _Validator | None = None, value: Node | None = None,
               data: Graph | None = None, mode: str | None = None) -> list[tuple[URIRef, int]]:
    """Score function. Without `value`, as for a new, empty form; with `value`, the
    focus node is that value node in `data` (the data graph). `mode` "editor" or
    "viewer" restricts the widgets to editors or viewers; None keeps both."""
    validator = validator or _Validator(shapes, scoring)
    value_validator = None if value is None else _ValueValidator(value, data if data is not None else Graph(), scoring)
    scores = []
    kinds = WIDGET_KINDS.get(mode)
    for s in set(scoring.subjects(RDF.type, SHUI.WidgetScore)):
        widget = scoring.value(s, SHUI.widget)
        if kinds and not any((widget, RDF.type, kind) in scoring for kind in kinds):
            continue
        scores.append((int(scoring.value(s, SHUI.score)), scoring.value(s, SHUI.widget), s))
    scores.sort(key=lambda t: (-t[0], str(t[1])))

    results: list[tuple[URIRef, int]] = []
    seen: set[Node] = set()
    for score, widget, matcher in scores:
        if widget in seen:
            continue
        if (_matches(matcher, prop_shape, validator, value_validator)
                and _accepted(widget, prop_shape, validator, value_validator)):
            results.append((widget, score))
            seen.add(widget)
    return results


def band(score: int | None) -> str:
    if score is None:
        return "none"
    if score >= 40:
        return "enforcing"
    if score >= 30:
        return "native"
    if score >= 20:
        return "strong"
    if score >= 10:
        return "constraint"
    if score >= 1:
        return "fallback"
    return "discouraged"
