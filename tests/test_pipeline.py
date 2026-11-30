"""Checks the plumbing without calling the API: a stand-in client returns fixed answers."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evaluate import report, score  # noqa: E402
from triage import Triage, triage  # noqa: E402


def fake_client(parsed, stop_reason="end_turn"):
    calls = []

    def parse(**kw):
        calls.append(kw)
        return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason)

    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse))), calls


ANSWER = Triage(category="billing", urgency="high", sentiment="frustrated", summary="Charged twice.",
                needs_human=True, draft_reply="Hi Priya, sorry about that. Sam from Notewise")


def test_triage_sends_policy_and_schema():
    client, calls = fake_client(ANSWER)
    assert triage(client, "Subject: Charged twice") == ANSWER
    kw = calls[0]
    assert kw["output_format"] is Triage and "Refunds" in kw["system"]
    assert kw["fallbacks"] == "default" and kw["output_config"] == {"effort": "low"}


def test_refusal_is_raised():
    client, _ = fake_client(None, stop_reason="refusal")
    with pytest.raises(RuntimeError, match="declined"):
        triage(client, "x")


def test_scoring_and_report():
    tickets = json.loads((Path(__file__).resolve().parent.parent / "data/tickets.json").read_text())[:2]
    second = ANSWER.model_copy(update={"category": "billing"})  # wrong on purpose: label is account_access
    s = score(tickets, [ANSWER, second])
    assert s["category"] == 0.5
    md = report(tickets, [ANSWER, second], s)
    assert "label: account_access" in md and "| category | 50% |" in md
