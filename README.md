# SHACL UI evaluation

Evaluation of the [W3C SHACL 1.2 User Interfaces](https://www.w3.org/TR/shacl12-ui/) widget-matching shapes on real-world application-profile shapes graphs.

All results refer to the specification snapshot recorded in [`freeze.md`](freeze.md).

## Contents

| Path | What |
|---|---|
| `widgets/` | Widget definitions and matcher shapes, copied from `w3c/data-shapes` at the frozen commit (W3C Software and Document License) |
| `profiles/` | Application-profile shapes graphs used as input; sources and licenses in `profiles/SOURCES.md` |
| `collect_facts.py` | Collects the counts reported in the paper into `results/facts.json` |
| `results/` | Generated results |

## Reproduce

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -I collect_facts.py --repo <path to a w3c/data-shapes clone> \
  --commit b59a977a336fd7e99a1312318923fc2ceaca7ba8 \
  --wd-url https://www.w3.org/TR/2026/WD-shacl12-ui-20261120/
```

`collect_facts.py` needs the [GitHub CLI](https://cli.github.com/) (`gh`) and a clone of `w3c/data-shapes` with the `agenda` branch fetched.

## License

Code: [MIT](LICENSE). Files in `widgets/` and `profiles/` keep their original licenses.
