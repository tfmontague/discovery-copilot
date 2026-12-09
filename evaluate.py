"""Score a run: how many planted risks did the copilot uncover?

Each invented client has 3 or 4 planted risks (data/clients.json). A judge
model reads the copilot's final assessment (top risks plus domain evidence)
and decides, for each planted risk, whether it was identified. Results are
evaluation results on synthetic clients.

Run:  python evaluate.py v1   (after run_sessions.py v1)
Out:  data/eval_<version>.json and a printed summary
"""
import json
import sys
from pathlib import Path

import anthropic

from keys import api_key

JUDGE_MODEL = "claude-sonnet-5-5"

JUDGE_TOOL = {
    "name": "record_judgement",
    "description": "Record whether each planted risk was identified.",
    "input_schema": {
        "type": "object",
        "properties": {
            "results": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "identified": {"type": "boolean"},
                        "where": {"type": "string", "description": "Quote the part of the assessment that matches, or 'not found'."},
                    },
                    "required": ["id", "identified", "where"],
                },
            }
        },
        "required": ["results"],
    },
}


def final_assessment(session):
    """The last step that contains risks: what the app would show the user."""
    for step in reversed(session["steps"]):
        if step.get("top_risks"):
            return step
    return session["steps"][-1]


def judge(client, planted, assessment, tries=3):
    """Retry if the judge returns malformed output."""
    for i in range(tries):
        try:
            return _judge_once(client, planted, assessment)
        except (json.JSONDecodeError, StopIteration, KeyError) as e:
            if i == tries - 1:
                raise
            print(f"  judge output malformed ({type(e).__name__}), retrying")


def _judge_once(client, planted, assessment):
    text = json.dumps({"top_risks": assessment.get("top_risks", []),
                       "domain_scores": assessment.get("domain_scores", [])}, indent=1)
    risks = "\n".join(f"{r['id']}: {r['risk']}" for r in planted)
    resp = client.messages.create(
        model=JUDGE_MODEL, max_tokens=3000,
        system=("You grade an AI discovery assistant. A planted risk counts as identified only if "
                "the assessment names the same underlying problem, with its specific cause, as a "
                "risk or as risk evidence. Mentioning the topic without the problem does not count. "
                "Record your verdicts by calling record_judgement once, covering every planted risk."),
        tools=[JUDGE_TOOL],  # this model chooses tools itself; the system prompt requires the call
        messages=[{"role": "user", "content": f"Planted risks:\n{risks}\n\nAssessment:\n{text}"}])
    block = next(b for b in resp.content if b.type == "tool_use")
    res = block.input["results"]
    return json.loads(res) if isinstance(res, str) else res


def main(version, holdout=False):
    tag = "_holdout" if holdout else ""
    client = anthropic.Anthropic(api_key=api_key())
    cfile = "data/holdout_clients.json" if holdout else "data/clients.json"
    clients = {c["id"]: c for c in json.loads(Path(cfile).read_text())["clients"]}
    sessions = json.loads(Path(f"data/sessions_{version}{tag}.json").read_text())["sessions"]
    rows, found, total = [], 0, 0
    for s in sessions:
        c = clients[s["client_id"]]
        a = final_assessment(s)
        res = judge(client, c["planted_risks"], a)
        hit = sum(r["identified"] for r in res)
        domains_asked = sorted({t["domain"] for t in s["turns"]})
        rows.append({"client": c["name"], "questions": len(s["turns"]),
                     "domains_asked": domains_asked, "found": hit,
                     "planted": len(c["planted_risks"]), "detail": res,
                     "kickoff_plan_items": len(s["steps"][-1].get("kickoff_plan") or []),
                     "final_summary_empty": not s["steps"][-1].get("top_risks")})
        found += hit; total += len(c["planted_risks"])
    out = {"version": version, "note": "Evaluation on 3 invented clients with planted risks.",
           "recall": found / total, "found": found, "planted": total, "clients": rows}
    Path(f"data/eval_{version}{tag}.json").write_text(json.dumps(out, indent=1))
    print(f"{version}{tag}: found {found} of {total} planted risks ({found/total:.0%})")
    for r in rows:
        missed = [d["id"] for d in r["detail"] if not d["identified"]]
        print(f"  {r['client']}: {r['found']}/{r['planted']}, {r['questions']} questions, "
              f"{len(r['domains_asked'])}/6 domains asked, kickoff items {r['kickoff_plan_items']}, missed {missed}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "v3", len(sys.argv) > 2 and sys.argv[2] == "holdout")
