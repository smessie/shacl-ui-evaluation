#!/usr/bin/env python3
"""Collect the counts reported in the paper into results/facts.json.

Widget counts are read from the widget files copied at the freeze commit
(see freeze.md). GitHub counts come from the `gh` CLI, meeting counts from
the `agenda` branch of a local w3c/data-shapes clone.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

from rdflib import Graph, Namespace
from rdflib.namespace import RDF, SH

SHUI = Namespace("http://www.w3.org/ns/shacl-ui/")
MEETING = re.compile(r"(\d{4}-\d{2}-\d{2})\.md$")
REPO = "w3c/data-shapes"

UNITS = [
    "issues", "PRs", "pull requests", "participants", "meetings", "calls",
    "editors", "viewers", "widgets", "widget scores", "accept matchers",
    "matcher shapes", "node shapes", "property shapes", "property UI components", "components",
]


def _widget_graph(widgets_dir: Path) -> Graph:
    g = Graph()
    for path in sorted(widgets_dir.rglob("*.ttl")):
        if path.name != "score-validator.ttl":
            g.parse(path)
    return g


def count_widgets(widgets_dir: Path) -> dict[str, int]:
    g = _widget_graph(widgets_dir)
    return {
        "widgets_editors": len(list((widgets_dir / "editors").glob("*.ttl"))),
        "widgets_viewers": len(list((widgets_dir / "viewers").glob("*.ttl"))),
        "widget_scores": len(set(g.subjects(RDF.type, SHUI.WidgetScore))),
        "accept_matchers": len(set(g.subjects(RDF.type, SHUI.WidgetAcceptMatcher))),
        "matcher_shapes": len(set(g.subjects(RDF.type, SH.NodeShape))),
    }


def _meeting_dates(names: list[str]) -> list[str]:
    return sorted(m.group(1) for n in names if (m := MEETING.search(n)))


def count_meetings(names: list[str]) -> int:
    return len(_meeting_dates(names))


def first_meeting(names: list[str]) -> str:
    return _meeting_dates(names)[0]


def search_query(query: str, until: str) -> str:
    return f"repo:{REPO} {query} created:<={until}"


def eval_facts(summary: dict) -> dict:
    """Per-profile evaluation numbers for the paper, generated from results/summary.json."""
    return {
        name: {"property_ui_components": entry["property_shapes"], **entry["bands"],
               "dropped_max_n": entry["normalization"]["dropped_max_n"]}
        for name, entry in summary.items()
    }


def _gh_count(query: str, until: str) -> int:
    out = subprocess.run(
        ["gh", "api", "-X", "GET", "search/issues", "-f", f"q={search_query(query, until)}",
         "--jq", ".total_count"],
        check=True, capture_output=True, text=True,
    )
    return int(out.stdout.strip())


PARTICIPANTS_QUERY = """
query($q: String!, $after: String) {
  search(query: $q, type: ISSUE, first: 50, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on Issue { author { login } comments(first: 100) { nodes { author { login } } } }
      ... on PullRequest { author { login } comments(first: 100) { nodes { author { login } } }
                           reviews(first: 100) { nodes { author { login } } } }
    }
  }
}
"""


BOTS = {"Copilot", "copilot-pull-request-reviewer", "copilot-swe-agent"}


def is_bot(login: str) -> bool:
    return login.endswith("[bot]") or login in BOTS


def participants(until: str) -> int:
    logins: set[str] = set()
    after = None
    while True:
        cmd = ["gh", "api", "graphql", "-f", f"query={PARTICIPANTS_QUERY}",
               "-f", f"q={search_query('label:UI', until)}"]
        if after:
            cmd += ["-f", f"after={after}"]
        data = json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
        search = data["data"]["search"]
        for node in search["nodes"]:
            people = [node.get("author")]
            people += [c.get("author") for c in node.get("comments", {}).get("nodes", [])]
            people += [r.get("author") for r in node.get("reviews", {}).get("nodes", [])]
            for person in people:
                if person and person.get("login"):
                    logins.add(person["login"])
        if not search["pageInfo"]["hasNextPage"]:
            break
        after = search["pageInfo"]["endCursor"]
    return len({login for login in logins if not is_bot(login)})


def spec_editors(repo: Path, commit: str) -> int:
    html = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:shacl12-ui/index.html"],
                          check=True, capture_output=True, text=True).stdout
    block = html[html.index("editors:"):]
    block = block[:block.index("]")]
    return len(re.findall(r"\bname\s*:", block))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="local w3c/data-shapes clone")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--wd-url", required=True)
    parser.add_argument("--freeze-date", required=True, help="YYYY-MM-DD; GitHub counts are bounded by it")
    parser.add_argument("--agenda-commit", required=True, help="commit of the agenda branch to count minutes from")
    parser.add_argument("--summary", type=Path, default=Path("results/summary.json"))
    parser.add_argument("--proposed-summary", type=Path, default=Path("results/proposed/summary.json"))
    parser.add_argument("--widgets", type=Path, default=Path("widgets"))
    parser.add_argument("--out", type=Path, default=Path("results/facts.json"))
    args = parser.parse_args()

    names = subprocess.run(["git", "-C", str(args.repo), "ls-tree", "-r", "--name-only",
                            args.agenda_commit, "ui-tf/meetings/"],
                           check=True, capture_output=True, text=True).stdout.splitlines()
    facts = json.loads(args.out.read_text()) if args.out.exists() else {}
    facts.update({
        "freeze_date": args.freeze_date,
        "agenda_commit": args.agenda_commit,
        "freeze_commit": args.commit,
        "wd_url": args.wd_url,
        "ui_issues": _gh_count("label:UI is:issue", args.freeze_date),
        "ui_prs": _gh_count("label:UI is:pr", args.freeze_date),
        "ui_prs_merged": _gh_count("label:UI is:pr is:merged", args.freeze_date),
        "participants": participants(args.freeze_date),
        "tf_meetings": count_meetings(names),
        "first_meeting": first_meeting(names),
        "editors_count": spec_editors(args.repo, args.commit),
        **count_widgets(args.widgets),
        "eval": eval_facts(json.loads(args.summary.read_text())) if args.summary.exists() else {},
        "eval_proposed": (eval_facts(json.loads(args.proposed_summary.read_text()))
                          if args.proposed_summary.exists() else {}),
        "_units": UNITS,
        "_methods": {
            "participants": "distinct GitHub logins (excluding bots) that authored, "
                            "commented on or reviewed an issue or PR labelled UI in w3c/data-shapes",
            "tf_meetings": "dated minutes files ui-tf/meetings/YYYY-MM-DD.md on the agenda branch",
            "matcher_shapes": "sh:NodeShape instances in the widget files and score-shapes.ttl "
                              "(score-validator.ttl excluded)",
        },
    })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in facts.items() if not k.startswith("_")}, indent=2))


if __name__ == "__main__":
    main()
