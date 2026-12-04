# Proposed widget scores

Changes to the built-in widget scores that the evaluation suggests, posted to the SHACL UI task force on
[w3c/data-shapes#1480](https://github.com/w3c/data-shapes/issues/1480#issuecomment-7383284685) in reply to PR #1481.
Run them with `run.py --extra-scoring proposals/issue-1480.ttl --out results/proposed`.
In `issue-1480.ttl`, `X eval:replaces Y` removes the built-in matcher `Y` before `X` is added.

| Change | Score | Shapes graph | Data graph |
|---|---:|---|---|
| `shui:EnumSelectEditor` (replaces its 30) | 40 | `sh:in` | – |
| `shui:AutoCompleteEditor` (replaces its 10, which also required `sh:nodeKind sh:IRI`) | 10 | `sh:class`, node kind not `sh:BlankNode` | `shui:isIRI` |
| `shui:AutoCompleteEditor` | 20 | `shui:searchQuery` | `shui:isIRI` |
| `shui:SubClassEditor` | 20 | `sh:rootClass` | `shui:isIRI` |
| `shui:IRIEditor` | 10 | `sh:nodeKind sh:BlankNodeOrIRI`, no `sh:class` | `shui:isIRI` |
| `shui:InstancesSelectEditor` (replaces its 0) | 0 | `sh:class`, node kind not `sh:BlankNode` | – |
| `shui:DetailsEditor` (replaces its 0, which had no shapes-graph condition) | 0 | `sh:class`, `sh:node`, or node kind IRI, BlankNode or BlankNodeOrIRI | IRI or blank node |
| `shui:IRIEditor` (replaces its 0) | 1 | – | `shui:isIRI` |

Motivation, in short:

- `sh:class` alone, or with `sh:nodeKind sh:BlankNodeOrIRI`, only yielded `shui:InstancesSelectEditor` at 0, although a literal can never conform to `sh:class`.
- `sh:nodeKind sh:BlankNodeOrIRI` without `sh:class` had no widget at all.
- `sh:in` at 30 only beat a native match for an existing value (e.g. a text field for a string) through the tie-break by widget IRI. Band 40 is proposed for constraint-enforcing matches, with `sh:in` as its only built-in member.
- A nested form (`shui:DetailsEditor`) should not be the default where another widget fits, because existing data can be nested deeply. It stays selectable at 0 and is the default only where nothing else can produce a valid value (`sh:nodeKind sh:BlankNode`, `sh:node` alone). Its score had only a data-graph condition, so it was never offered for a new value, and for an existing IRI it won the tie at 0 with the IRI editor.

The proposal also rewords the descriptions of bands 0 and 1 instead of adding a fallback score; that does not affect the scores.
