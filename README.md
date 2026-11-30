# SHACL UI evaluation

Evaluation of the [W3C SHACL 1.2 User Interfaces](https://www.w3.org/TR/shacl12-ui/) widget-matching shapes on real-world application-profile shapes graphs.

All results refer to the specification snapshot recorded in [`freeze.md`](freeze.md).

## Contents

| Path | What |
|---|---|
| `widgets/` | Widget definitions and matcher shapes, copied from `w3c/data-shapes` at the frozen commit (W3C Software and Document License) |
| `profiles/` | Application-profile shapes graphs used as input; sources and licenses in `profiles/SOURCES.md` |
| `shacl_ui_eval/` | Score function of the specification without a focus node (`scoring.py`) and cardinality repair (`normalize.py`) |
| `run.py` | Scores every property UI component of a profile; writes `results/<name>.csv` and `results/summary.json` |
| `collect_facts.py` | Collects the counts reported in the paper into `results/facts.json` |
| `proposals/` | Proposed additional widget scores for the task force, with motivation |
| `results/` | Generated results; `results/proposed/` with the proposals applied |

## Reproduce

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
for p in vl eu nl; do .venv/bin/python run.py --profile profiles/$p/*.ttl --name dcat-ap-$p; done
for p in vl eu nl; do .venv/bin/python run.py --profile profiles/$p/*.ttl --name dcat-ap-$p \
  --extra-scoring proposals/*.ttl --out results/proposed; done
.venv/bin/python -I collect_facts.py --repo <path to a w3c/data-shapes clone> \
  --commit 225b02227b166dd075c14899f11bb9fed1dfff4d \
  --wd-url https://www.w3.org/TR/2026/WD-shacl12-ui-20261120/ \
  --freeze-date 2026-11-30 --agenda-commit d460d9e18a993e0b8131cd6dbf844c3e341fbcff
```

### Method

Widgets are selected as for a new, empty form: the score function of the specification is evaluated without a focus node, so only `shui:shapesGraphShape` matchers are checked against the shapes graph: a widget score that has only a `shui:dataGraphShape` never matches, and an accept matcher that has only a `shui:dataGraphShape` accepts. As an approximation of the property UI component, property shapes of the same node shape with the same path are merged first, so constraints split over several layer files are scored together. `sh:property` references to nodes without any triples are reported as dangling and not scored. Widgets pinned with `shui:editor` or `shui:viewer` are not considered, as none of the profiles declares one. Each component is assigned the band of its best-scoring widget, using the score conventions of the specification (30 native, 20 strong, 10 constraint, 1 fallback, 0 discouraged, none).

`collect_facts.py` needs the [GitHub CLI](https://cli.github.com/) (`gh`) and a clone of `w3c/data-shapes` with the `agenda` branch fetched.

## License

Code: [MIT](LICENSE). Files in `widgets/` and `profiles/` keep their original licenses.

### Proposed scores

`proposals/` holds widget matchers that the evaluation suggests adding to the built-in widgets; see [`proposals/README.md`](proposals/README.md). Their results are in `results/proposed/`.
