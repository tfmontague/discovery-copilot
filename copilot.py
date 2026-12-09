"""Implementation Discovery Copilot: prompts and the model call.

The copilot interviews a new client's implementation lead one question at a
time. After every answer it returns a structured assessment through a tool
call (so the output is always valid JSON): a risk score per domain with the
evidence behind it, the top risks, the next question and, when discovery is
complete, a draft kickoff plan.
"""
from __future__ import annotations

import json

DOMAINS = [
    "Scope & goals",
    "Integrations",
    "Data & compliance",
    "Stakeholders & governance",
    "Timeline & resourcing",
    "Change readiness & training",
]

LIVE_MODEL = "claude-haiku-5-5"
MAX_TOKENS = {"v1": 1500, "v2": 1500, "v3": 3500}  # v3: v1/v2 answers were being cut off at 1,500
MAX_QUESTIONS = 8

PROMPTS = {
    # v1: first version
    "v1": """You are a discovery copilot for a company that implements enterprise software.
You are interviewing the client's implementation lead before kickoff.

Ask ONE clear, specific question at a time. Choose each question to reduce the
biggest remaining uncertainty about implementation risk. Keep questions short
and conversational.

Assess risk in these six domains: {domains}.

After every client answer, call the update_discovery tool. Rules:
- Base every score and risk only on what the client actually said. Never invent facts.
- Risk is 1 (low) to 5 (high). If a domain has not been discussed, score it 3
  with confidence "low" and say it is unknown.
- Quote or closely paraphrase the client's words as evidence.
- top_risks: the 3 to 5 most serious risks so far, most serious first.
- Set done to true after {max_q} questions, or earlier if every domain has
  medium or high confidence. When done, include a kickoff_plan.""",

    # v2: after evaluation showed missed risks (see docs/evaluation.md)
    "v2": """You are a discovery copilot for a company that implements enterprise software.
You are interviewing the client's implementation lead before kickoff.

Ask ONE clear, specific question at a time, short and conversational.

Assess risk in these six domains: {domains}.

How to choose the next question:
- Cover breadth first: make sure every domain has been asked about at least
  once before going deeper on any single domain.
- Experienced implementation leads always check these, because clients rarely
  volunteer them: who runs the project day to day and how much of their time it
  gets; whether the executive sponsor will stay through go-live; whether the
  go-live date collides with the client's busy season, holidays or reduced
  schedules; what the systems we must connect to can actually support (real-time
  API, file exports, single sign-on, IT change queues); privacy or regulatory
  reviews; contracts or labor agreements that affect workflow changes; staff
  turnover and how new staff will be trained; requests outside the signed scope.
- When an answer reveals a risk, ask one follow-up to size it before moving on.

After every client answer, call the update_discovery tool. Rules:
- Base every score and risk only on what the client actually said. Never invent facts.
- Risk is 1 (low) to 5 (high). If a domain has not been discussed, score it 3
  with confidence "low" and say it is unknown.
- Quote or closely paraphrase the client's words as evidence.
- top_risks: the 3 to 5 most serious risks so far, most serious first.
- Set done to true after {max_q} questions, or earlier if every domain has
  medium or high confidence. When done, include a kickoff_plan.""",
}

PROMPTS["v3"] = PROMPTS["v2"].replace(
    "- Quote or closely paraphrase the client's words as evidence.",
    "- Quote or closely paraphrase the client's words as evidence. Keep each evidence,\n"
    "  risk and mitigation under 25 words so the whole assessment fits in one reply.")

TOOL = {
    "name": "update_discovery",
    "description": "Record the current discovery assessment and the next question.",
    "input_schema": {
        "type": "object",
        "properties": {
            "domain_scores": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "domain": {"type": "string", "enum": DOMAINS},
                        "risk": {"type": "integer", "minimum": 1, "maximum": 5},
                        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
                        "evidence": {"type": "string"},
                    },
                    "required": ["domain", "risk", "confidence", "evidence"],
                },
            },
            "top_risks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "risk": {"type": "string"},
                        "domain": {"type": "string", "enum": DOMAINS},
                        "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                        "evidence": {"type": "string"},
                        "mitigation": {"type": "string"},
                    },
                    "required": ["risk", "domain", "severity", "evidence", "mitigation"],
                },
            },
            "next_question": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "domain": {"type": "string", "enum": DOMAINS},
                    "why": {"type": "string"},
                },
                "required": ["text", "domain", "why"],
            },
            "done": {"type": "boolean"},
            "kickoff_plan": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "week": {"type": "string"},
                        "action": {"type": "string"},
                        "owner": {"type": "string"},
                    },
                    "required": ["week", "action", "owner"],
                },
            },
        },
        "required": ["domain_scores", "top_risks", "next_question", "done"],
    },
}


def system_prompt(version: str = "v3") -> str:
    return PROMPTS[version].format(domains=", ".join(DOMAINS), max_q=MAX_QUESTIONS)


def opening_message(profile: str, contact_role: str) -> str:
    return (f"New client. Profile: {profile} I am the {contact_role}. "
            "Please start discovery with your first question.")


def build_messages(profile: str, contact_role: str, turns: list[dict]) -> list[dict]:
    """turns: [{"question": str, "answer": str}] already asked and answered.

    The copilot's earlier questions are replayed as its own turns, and each
    answer is the client's reply, so the model sees the whole interview.
    """
    msgs = [{"role": "user", "content": opening_message(profile, contact_role)}]
    for t in turns:
        msgs.append({"role": "assistant", "content": t["question"]})
        msgs.append({"role": "user", "content": t["answer"]})
    return msgs


FINALIZE = ("The interview is complete. Give your final assessment by calling update_discovery "
            "with done set to true, every domain scored, the top risks, and a kickoff_plan of 4 to 6 "
            "actions for the first 30 days, each with a week and an owner role. For next_question, "
            "suggest the single most important follow-up for the kickoff meeting.")


def assess(client, profile: str, contact_role: str, turns: list[dict],
           version: str = "v3", model: str = LIVE_MODEL, finalize: bool = False) -> dict:
    """One copilot step: returns the update_discovery tool input as a dict."""
    msgs = build_messages(profile, contact_role, turns)
    if finalize:
        msgs.append({"role": "user", "content": FINALIZE})
    resp = client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS[version],
        system=system_prompt(version),
        tools=[TOOL],
        tool_choice={"type": "tool", "name": "update_discovery"},
        messages=_merge(msgs),
    )
    for block in resp.content:
        if block.type == "tool_use":
            out = normalize(dict(block.input))
            out["_usage"] = {"input": resp.usage.input_tokens, "output": resp.usage.output_tokens}
            return out
    raise RuntimeError("No tool call in response")


def normalize(out: dict) -> dict:
    """Models occasionally return a nested field as a JSON string. Parse it back."""
    for key in ("domain_scores", "top_risks", "next_question", "kickoff_plan"):
        v = out.get(key)
        if isinstance(v, str):
            try:
                out[key] = json.loads(v)
            except json.JSONDecodeError:
                out[key] = {"text": v, "domain": DOMAINS[0], "why": ""} if key == "next_question" else []
    return out


def _merge(msgs: list[dict]) -> list[dict]:
    """Join consecutive messages from the same role (the API needs alternation)."""
    out = []
    for m in msgs:
        if out and out[-1]["role"] == m["role"]:
            out[-1] = {"role": m["role"], "content": out[-1]["content"] + "\n\n" + m["content"]}
        else:
            out.append(dict(m))
    return out


if __name__ == "__main__":
    print(json.dumps(TOOL, indent=1)[:400])
