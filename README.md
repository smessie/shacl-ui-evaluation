# SHACL UI evaluation

Evaluation of the [W3C SHACL 1.2 User Interfaces](https://www.w3.org/TR/shacl12-ui/) widget-matching shapes on real-world application-profile shapes graphs.

All results refer to the specification snapshot recorded in [`freeze.md`](freeze.md).

## Paper

The archived release of this repository is the resource described in the paper: a snapshot of the specification, the vocabulary and the widgets at the frozen commit (`spec/`, `widgets/`), with this evaluation.
It accompanies the ESWC 2027 Resource Track paper *SHACL UI: A W3C Vocabulary and Rendering Model for Deriving User Interfaces from SHACL Shapes*,
available at <https://smessie.github.io/Article-ESWC2027-SHACL-UI/>.

Archived release (v1.0.0): [10.5281/zenodo.25331177](https://doi.org/10.5281/zenodo.25331177); all versions: [10.5281/zenodo.25331176](https://doi.org/10.5281/zenodo.25331176).

## Contents

| Path | What |
|---|---|
| `spec/` | The specification (`index.html`) and the SHACL UI vocabulary (`shacl-ui.ttl`), copied from `w3c/data-shapes` at the frozen commit (W3C Software and Document License) |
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
  --commit cb1f9f5c766aadeba8b0c5d21e4a3d42c5297f03 \
  --wd-url https://www.w3.org/TR/2026/WD-shacl12-ui-20261217/ \
  --freeze-date 2026-12-17 --agenda-commit b34011227339cbce090bd1fe37e5d653b89e25ee
```

### Method

Widgets are selected as for a new, empty form: the score function of the specification is evaluated without a focus node, so only `shui:shapesGraphShape` matchers are checked against the shapes graph: a widget score that has only a `shui:dataGraphShape` never matches, and an accept matcher that has only a `shui:dataGraphShape` accepts. As an approximation of the property UI component, which combines the property shapes that share a focus node and a path, property shapes are merged first per target class (`sh:targetClass` of their node shape, or the node shape itself if it has none) and path. Constraints that a layered profile spreads over its own node shapes and those of its base profile are thus scored together. `sh:property` references to nodes without any triples are reported as dangling and not scored. Widgets pinned with `shui:editor` or `shui:viewer` are not considered, as none of the profiles declares one. Each component is assigned the band of its best-scoring widget, using the score conventions of the specification (30 native, 20 strong, 10 constraint, 1 fallback, 0 discouraged, none; 40 enforcing for the proposed band). The paper calls band 0 "applicable without evidence", the wording proposed in w3c/data-shapes#1480.

The scoring code also supports an existing value (a focus node in a data graph) and restricting the widgets to editors or viewers (`candidates(..., value=, data=, mode=)`). This case is covered by unit tests (`tests/test_values.py`) but is not used for the profile results.

`collect_facts.py` needs the [GitHub CLI](https://cli.github.com/) (`gh`) and a clone of `w3c/data-shapes` with the `agenda` branch fetched.

## License

Code: [MIT](LICENSE). Files in `spec/` and `widgets/` are under the W3C Software and Document License (see their `LICENSE.md`); files in `profiles/` keep the licenses listed in `profiles/SOURCES.md`.

### Proposed scores

`proposals/` holds the changes to the built-in widget scores that the evaluation suggests (added, replaced or removed matchers); see [`proposals/README.md`](proposals/README.md). Their results are in `results/proposed/`.
