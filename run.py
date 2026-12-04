#!/usr/bin/env python3
"""Score every property shape of an application profile with the SHACL UI
widget matchers (no focus node: widget selection for a new, empty form) and
write results/<name>.csv plus an entry in results/summary.json."""

import argparse
import csv
import json
import logging
from collections import Counter
from pathlib import Path

from rdflib import Graph, Literal
from rdflib.namespace import SH

from shacl_ui_eval.normalize import normalize_counts
from shacl_ui_eval.scoring import (
    SHUI, _Validator, add_scoring_file, aggregate_property_shapes, band, candidates, data_only_scores,
    load_scoring_graph, prepare_shapes, property_shapes,
)

# rdflib logs a traceback for every ill-typed literal such as "n"^^xsd:integer;
# these are counted in summary.json ("ill_typed_literals") instead of logged
logging.getLogger("rdflib.term").setLevel(logging.CRITICAL)

BANDS = ["enforcing", "native", "strong", "constraint", "fallback", "discouraged", "none"]


def _compact(node) -> str:
    text = str(node)
    return text.replace(str(SHUI), "shui:") if text.startswith(str(SHUI)) else text


def evaluate_profile(widgets: Path, profiles: list[Path], name: str, out: Path, normalize: bool = True,
                     extra_scoring: list[Path] | None = None) -> dict:
    scoring = load_scoring_graph(widgets)
    for extra in extra_scoring or []:
        add_scoring_file(scoring, extra)
    shapes = Graph()
    for profile in profiles:
        shapes.parse(profile)
    ill_typed = sum(1 for o in set(shapes.objects()) if isinstance(o, Literal) and o.ill_typed)
    report = {"cast_min": 0, "cast_max": 0, "dropped_max_n": 0}
    if normalize:
        shapes, report = normalize_counts(shapes)
    shapes = prepare_shapes(aggregate_property_shapes(shapes))
    validator = _Validator(shapes, scoring)

    rows, failed, dangling = [], [], []
    for prop in property_shapes(shapes):
        if (prop, SH.path, None) not in shapes:
            dangling.append(str(prop))
            continue
        try:
            result = candidates(prop, shapes, scoring, validator)
        except Exception as error:
            logging.warning("could not score %s: %s", prop, error)
            failed.append(str(prop))
            continue
        best_widget, best_score = result[0] if result else (None, None)
        rows.append({
            "focus": str(shapes.value(predicate=SH.property, object=prop)),
            "path": str(shapes.value(prop, SH.path)),
            "best_widget": _compact(best_widget) if best_widget else "",
            "best_score": "" if best_score is None else best_score,
            "band": band(best_score),
            "n_candidates": len(result),
        })

    rows.sort(key=lambda r: (r["focus"], r["path"]))
    out.mkdir(parents=True, exist_ok=True)
    with (out / f"{name}.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["focus"])
        writer.writeheader()
        writer.writerows(rows)

    bands = Counter(r["band"] for r in rows)
    entry = {
        "profile": [p.name for p in profiles],
        "extra_scoring": [p.name for p in extra_scoring or []],
        "property_shapes": len(rows) + len(failed),
        "bands": {b: bands.get(b, 0) for b in BANDS},
        "best_widgets": dict(Counter(r["best_widget"] for r in rows if r["best_widget"]).most_common()),
        "normalization": report,
        "data_only_scores_not_evaluated": data_only_scores(scoring),
        "failed_shapes": failed,
        "dangling_property_shapes": dangling,
        "validation_errors": validator.errors,
        "ill_typed_literals": ill_typed,
    }
    summary_path = out / "summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    summary[name] = entry
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--widgets", type=Path, default=Path("widgets"))
    parser.add_argument("--profile", type=Path, nargs="+", required=True, help="one or more layer files")
    parser.add_argument("--name", required=True)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--no-normalize", action="store_true")
    parser.add_argument("--extra-scoring", type=Path, nargs="*", default=[],
                        help="Turtle files with additional widget matchers, e.g. proposals/*.ttl")
    args = parser.parse_args()
    entry = evaluate_profile(args.widgets, args.profile, args.name, args.out, not args.no_normalize,
                             args.extra_scoring)
    print(json.dumps({k: v for k, v in entry.items() if k != "best_widgets"}, indent=2))


if __name__ == "__main__":
    main()
