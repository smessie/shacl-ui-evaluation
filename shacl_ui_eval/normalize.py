"""Repair cardinality values that are not valid SHACL.

Some published application profiles write sh:minCount / sh:maxCount as plain
strings (e.g. "1"), or use "n" (also as "n"^^xsd:integer) for an unbounded
maximum. SHACL requires
xsd:integer values, and an unbounded maximum is expressed by omitting
sh:maxCount.
"""

from rdflib import Graph, Literal
from rdflib.namespace import SH, XSD


def normalize_counts(g: Graph) -> tuple[Graph, dict[str, int]]:
    out = Graph()
    for prefix, namespace in g.namespaces():
        out.bind(prefix, namespace)
    report = {"cast_min": 0, "cast_max": 0, "dropped_max_n": 0}
    for s, p, o in g:
        if p in (SH.minCount, SH.maxCount) and isinstance(o, Literal) and not (
                o.datatype == XSD.integer and str(o).strip().isdigit()):
            key = "cast_min" if p == SH.minCount else "cast_max"
            if str(o).strip().isdigit():
                o = Literal(int(str(o).strip()), datatype=XSD.integer)
                report[key] += 1
            elif p == SH.maxCount and str(o).strip().lower() in ("n", "*"):
                report["dropped_max_n"] += 1
                continue
        out.add((s, p, o))
    return out, report
