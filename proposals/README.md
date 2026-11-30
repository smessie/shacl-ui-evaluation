# Proposed widget scores

Changes to the built-in widget scores that the evaluation suggests, for discussion in the SHACL UI task force.
Each file adds widget matchers to the scoring graph; run them with `run.py --extra-scoring proposals/*.ttl --out results/proposed`.

| File | Change | Motivation |
|---|---|---|
| `a-class.ttl` | `shui:AutoCompleteEditor` scores 10 when the shape has `sh:class` and no literal node kind | `sh:class` alone, or with `sh:nodeKind sh:BlankNodeOrIRI`, only yields `shui:InstancesSelectEditor` at 0 |
| `b-literal.ttl` | `shui:TextFieldEditor` scores 10 for `sh:nodeKind sh:Literal` | the band definition of 10 covers `sh:nodeKind`, but the built-in score is 0 |
| `c-blank-node-or-iri.ttl` | `shui:IRIEditor` scores 10 for `sh:nodeKind sh:BlankNodeOrIRI` without `sh:class` | only `sh:nodeKind sh:IRI` is scored today |
| `f-fallback.ttl` | `shui:TextFieldEditor` scores 1 without any condition | band 1 promises that some widget is always available, but no built-in matcher applies to a shape without type constraints |
