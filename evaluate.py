"""Run every made-up ticket in data/tickets.json through triage() and score it against
hand-written labels. Writes results.md with the scores and every ticket's draft reply.

Usage: python evaluate.py        (needs ANTHROPIC_API_KEY; 12 short calls, a few cents)
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

from triage import Triage, triage

FIELDS = ("category", "urgency", "needs_human")


def score(tickets: list[dict], results: list[Triage]) -> dict[str, float]:
    return {
        f: sum(getattr(r, f) == t["expect"][f] for t, r in zip(tickets, results)) / len(tickets)
        for f in FIELDS
    }


def report(tickets: list[dict], results: list[Triage], scores: dict[str, float]) -> str:
    lines = ["# Triage results", "", "| Field | Matches the label |", "| --- | --- |"]
    lines += [f"| {f} | {scores[f]:.0%} |" for f in FIELDS]
    lines += ["", "| Ticket | Category | Urgency | Needs a person | Summary |", "| --- | --- | --- | --- | --- |"]
    for t, r in zip(tickets, results):
        mark = lambda f: ("" if getattr(r, f) == t["expect"][f] else " ✗ (label: " + str(t["expect"][f]) + ")")
        lines.append(f"| {t['id']} | {r.category}{mark('category')} | {r.urgency}{mark('urgency')} | "
                     f"{r.needs_human}{mark('needs_human')} | {r.summary} |")
    lines += ["", "## Draft replies", ""]
    for t, r in zip(tickets, results):
        lines += [f"**{t['id']}** ({r.category}, {r.sentiment})", "", "> " + r.draft_reply.replace("\n", "\n> "), ""]
    return "\n".join(lines)


def main() -> None:
    tickets = json.loads(Path("data/tickets.json").read_text())
    client = anthropic.Anthropic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda t: triage(client, t["email"]), tickets))
    scores = score(tickets, results)
    Path("results.md").write_text(report(tickets, results, scores))
    print(", ".join(f"{f}: {s:.0%}" for f, s in scores.items()), "-> results.md")


if __name__ == "__main__":
    main()
