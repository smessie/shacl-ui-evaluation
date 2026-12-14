# SHACL UI evaluation

Evaluation of the [W3C SHACL 1.2 User Interfaces](https://www.w3.org/TR/shacl12-ui/) widget-matching shapes on real-world application-profile shapes graphs.

All results refer to the specification snapshot recorded in [`freeze.md`](freeze.md).

## Contents

| Path | What |
|---|---|
| `widgets/` | Widget definitions and matcher shapes, copied from `w3c/data-shapes` at the frozen commit (W3C Software and Document License) |
| `profiles/` | Application-profile shapes graphs used as input; sources and licenses in `profiles/SOURCES.md` |
| `shacl_ui_eval/` | Score function of the specification, with or without a focus node (`scoring.py`) and cardinality repair (`normalize.py`) |
| `run.py` | Scores every property UI component of a profile; writes `results/<name>.csv` and `results/summary.json` |
| `collect_facts.py` | Collects the counts reported in the paper into `results/facts.json` |
| `proposals/` | Proposed changes to the built-in widget scores (posted on w3c/data-shapes#1480), with motivation |
| `results/` | Generated results; `results/proposed/` with the proposals applied |

## Reproduce

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
for p in vl eu nl; do .venv/bin/python run.py --profile profiles/$p/*.ttl --name dcat-ap-$p; done
.venv/bin/python run.py --profile profiles/era/*.ttl --name era
for p in vl eu nl; do .venv/bin/python run.py --profile profiles/$p/*.ttl --name dcat-ap-$p \
  --extra-scoring proposals/*.ttl --out results/proposed; done
.venv/bin/python run.py --profile profiles/era/*.ttl --name era --extra-scoring proposals/*.ttl --out results/proposed
.venv/bin/python -I collect_facts.py --repo <path to a w3c/data-shapes clone> \
  --commit 74fd0ec90dbfba580ecb375debe5c20a035e39dd \
  --wd-url https://www.w3.org/TR/2026/WD-shacl12-ui-20261201/ \
  --freeze-date 2026-12-01 --agenda-commit be1082a0f51f66b12d6239e8909566043a9827fe
```

### Method

Widgets are selected as for a new, empty form: the score function of the specification is evaluated without a focus node, so only `shui:shapesGraphShape` matchers are checked against the shapes graph: a widget score that has only a `shui:dataGraphShape` never matches, and an accept matcher that has only a `shui:dataGraphShape` accepts. As an approximation of the property UI component, which combines the property shapes that share a focus node and a path, property shapes are merged first per target class (`sh:targetClass` of their node shape, or the node shape itself if it has none) and path. Constraints that a layered profile spreads over its own node shapes and those of its base profile are thus scored together. `sh:property` references to nodes without any triples are reported as dangling and not scored. Widgets pinned with `shui:editor` or `shui:viewer` are not considered, as none of the profiles declares one. Each component is assigned the band of its best-scoring widget, using the score conventions of the specification (30 native, 20 strong, 10 constraint, 1 fallback, 0 discouraged, none; 40 enforcing for the proposed band).

The scoring code also supports an existing value (a focus node in a data graph) and restricting the widgets to editors or viewers (`candidates(..., value=, data=, mode=)`). This case is covered by unit tests (`tests/test_values.py`) but is not used for the profile results.

`collect_facts.py` needs the [GitHub CLI](https://cli.github.com/) (`gh`) and a clone of `w3c/data-shapes` with the `agenda` branch fetched.

## License

Code: [MIT](LICENSE). Files in `widgets/` and `profiles/` keep their original licenses.

### Proposed scores

`proposals/` holds the changes to the built-in widget scores that the evaluation suggests (added, replaced or removed matchers); see [`proposals/README.md`](proposals/README.md). Their results are in `results/proposed/`.
