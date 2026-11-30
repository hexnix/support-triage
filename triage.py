"""Triage a customer-support email with Claude: sort it, rate urgency, and draft a reply.

Usage:
    python triage.py "Subject: Charged twice\n\nHi, I was billed two times this month..."
"""
from __future__ import annotations

import sys
from typing import Literal

import anthropic
from pydantic import BaseModel, Field

Category = Literal["billing", "bug", "account_access", "how_to", "feature_request", "cancellation", "spam"]
Urgency = Literal["low", "normal", "high"]


class Triage(BaseModel):
    category: Category
    urgency: Urgency = Field(description="high = money lost, locked out, or service down for them; low = idea or general question")
    sentiment: Literal["angry", "frustrated", "neutral", "happy"]
    summary: str = Field(description="One sentence a support lead can scan")
    needs_human: bool = Field(description="True for refunds, legal or safety issues, angry customers, or anything the reply can't resolve")
    draft_reply: str = Field(description="A short, warm reply in plain English; never promise refunds or dates the policy doesn't allow. Empty for spam.")


# The policy goes in the system prompt so every ticket is judged by the same rules.
SYSTEM = """You triage emails for the support team of Notewise, a note-taking app (Free and Pro at $8/month).

Policy the reply must follow:
- Refunds: only a person on the team can approve them. Say the request is passed on and they'll hear back within 1 business day.
- Double charges are always refunded once confirmed.
- Password resets: point to Settings > Account > Reset password, or notewise.example/reset.
- Bugs: thank them, ask for device, app version and steps if missing. No fix dates.
- Feature ideas: thank them and say the product team reads every one.
- Cancellations: confirm how (Settings > Plan > Cancel) and that notes stay readable on Free.

Write replies as "Sam from Notewise". Keep them under 120 words."""


def triage(client: anthropic.Anthropic, email: str) -> Triage:
    response = client.beta.messages.parse(
        model="claude-opus-5-5",
        max_tokens=4000,
        # Sorting one email is a simple task: low effort keeps it fast and cheap.
        output_config={"effort": "low"},
        output_format=Triage,
        # If a safety check declines, the API retries on a fallback model by itself.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM,
        messages=[{"role": "user", "content": email}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this email; send it to a person.")
    if response.parsed_output is None:
        raise RuntimeError(f"No usable answer (stop reason: {response.stop_reason}).")
    return response.parsed_output


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    result = triage(anthropic.Anthropic(), sys.argv[1].replace("\\n", "\n"))
    print(result.model_dump_json(indent=2))
