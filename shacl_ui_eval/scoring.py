"""SHACL UI score function without a focus node.

Implements the Validation, Matcher, Accept and Score functions of the SHACL 1.2
UI specification (section "Scoring System", frozen commit in freeze.md) for
the case where no focus node is given, i.e. widget selection for a new,
empty form: only shui:shapesGraphShape matchers are evaluated, against the
property shape in the shapes graph. A matcher with a shui:dataGraphShape and
no shui:shapesGraphShape never matches in this mode.
"""

import logging
from pathlib import Path

from pyshacl import validate
from rdflib import BNode, Graph, Namespace, URIRef
from rdflib.namespace import RDF, SH
from rdflib.term import Node

SHUI = Namespace("http://www.w3.org/ns/shacl-ui/")
log = logging.getLogger(__name__)


def load_scoring_graph(widgets_dir: Path) -> Graph:
    g = Graph()
    for path in sorted(Path(widgets_dir).rglob("*.ttl")):
        if path.name != "score-validator.ttl":
            g.parse(path)
    return g


def aggregate_property_shapes(shapes: Graph) -> Graph:
    """Merge property shapes of the same node shape with the same (IRI) path.

    Mirrors the Property UI Component of the rendering model, which combines
    the constraints of all property shapes sharing a focus node and path, so
    that layered profiles (constraints split over several files) are scored
    as a whole. Property shapes with complex paths are left as they are.
    """
    groups: dict[tuple[Node, Node], list[Node]] = {}
    for parent, prop in shapes.subject_objects(SH.property):
        path = shapes.value(prop, SH.path)
        if isinstance(path, URIRef):
            groups.setdefault((parent, path), []).append(prop)
    out = Graph()
    out += shapes
    for (parent, _), members in groups.items():
        if len(members) < 2:
            continue
        merged = BNode()
        out.add((parent, SH.property, merged))
        for member in members:
            for p, o in shapes.predicate_objects(member):
                out.add((merged, p, o))
            out.remove((member, None, None))
            out.remove((parent, SH.property, member))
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


def _matches(matcher: Node, prop_shape: Node, validator: _Validator) -> bool:
    scoring = validator.scoring
    shapes_shapes = list(scoring.objects(matcher, SHUI.shapesGraphShape))
    data_shapes = list(scoring.objects(matcher, SHUI.dataGraphShape))
    if data_shapes and not shapes_shapes:
        return False
    return all(validator.conforms(prop_shape, s) for s in shapes_shapes)


def _accepted(widget: Node, prop_shape: Node, validator: _Validator) -> bool:
    matchers = [m for m in validator.scoring.subjects(SHUI.widget, widget)
                if (m, RDF.type, SHUI.WidgetAcceptMatcher) in validator.scoring]
    # Accept function without a focus node: a matcher without a shui:shapesGraphShape accepts.
    return all(
        (m, SHUI.shapesGraphShape, None) not in validator.scoring or _matches(m, prop_shape, validator)
        for m in matchers
    )


def data_only_scores(scoring: Graph) -> int:
    return sum(
        1 for s in set(scoring.subjects(RDF.type, SHUI.WidgetScore))
        if (s, SHUI.dataGraphShape, None) in scoring and (s, SHUI.shapesGraphShape, None) not in scoring
    )


def candidates(prop_shape: Node, shapes: Graph, scoring: Graph,
               validator: _Validator | None = None) -> list[tuple[URIRef, int]]:
    validator = validator or _Validator(shapes, scoring)
    scores = []
    for s in set(scoring.subjects(RDF.type, SHUI.WidgetScore)):
        scores.append((int(scoring.value(s, SHUI.score)), scoring.value(s, SHUI.widget), s))
    scores.sort(key=lambda t: (-t[0], str(t[1])))

    results: list[tuple[URIRef, int]] = []
    seen: set[Node] = set()
    for score, widget, matcher in scores:
        if widget in seen:
            continue
        if _matches(matcher, prop_shape, validator) and _accepted(widget, prop_shape, validator):
            results.append((widget, score))
            seen.add(widget)
    return results


def band(score: int | None) -> str:
    if score is None:
        return "none"
    if score >= 30:
        return "native"
    if score >= 20:
        return "strong"
    if score >= 10:
        return "constraint"
    if score >= 1:
        return "fallback"
    return "discouraged"
