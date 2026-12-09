"""Run simulated discovery interviews and save them.

For each invented client, the copilot asks questions and a simulated client
answers from a hidden fact sheet. Every step's assessment is saved, so the
demo can replay how the risk picture changes as the interview goes on.

Run:  python run_sessions.py v1      (or v2)
Out:  data/sessions_<version>.json
Cost: roughly $0.10 to $0.30 per full run (3 interviews).
"""
import json
import sys
import time
from pathlib import Path

import anthropic

from copilot import MAX_QUESTIONS, assess
from keys import api_key

SIM_MODEL = "claude-sonnet-5-5"   # plays the client; build-time only


def client_answer(client, c, question, history):
    facts = "\n".join(f"- {f}" for f in c["fact_sheet"])
    system = (f"You are role-playing the {c['contact_role']} at {c['name']} ({c['profile']}) "
              "in a discovery call with your software vendor.\n\nWhat you know:\n" + facts +
              "\n\nAnswer the question naturally in 2 to 4 sentences, as a busy professional would. "
              "Share only facts relevant to what was asked; do not volunteer unrelated facts. "
              "If asked about something not covered above, give a short, plausible, neutral answer "
              "and do not invent new problems. Never mention that you are role-playing.")
    convo = "".join(f"Vendor: {h['question']}\nYou: {h['answer']}\n" for h in history)
    resp = client.messages.create(
        model=SIM_MODEL, max_tokens=2000, system=system,
        messages=[{"role": "user", "content": (convo + f"Vendor: {question}\nYou:").strip()}])
    return next(b.text for b in resp.content if b.type == "text").strip()


def run(version, clients_file="data/clients.json", tag=""):
    key = api_key()
    if not key:
        sys.exit("No API key found in the environment or .streamlit/secrets.toml")
    client = anthropic.Anthropic(api_key=key)
    clients = json.loads(Path(clients_file).read_text())["clients"]
    sessions, usage = [], {"input": 0, "output": 0}
    for c in clients:
        turns, steps = [], []
        for i in range(MAX_QUESTIONS + 1):
            for attempt in range(2):  # retry once if a required field is missing
                a = assess(client, c["profile"], c["contact_role"], turns, version=version)
                u = a.pop("_usage"); usage["input"] += u["input"]; usage["output"] += u["output"]
                if a.get("done") or a.get("next_question"):
                    break
                print(f"  {c['id']} step {i}: no next_question, retrying")
            if not a.get("next_question"):
                a["done"] = True
            asked = {t["domain"] for t in turns}
            if version != "v1" and a.get("done") and a.get("next_question") and len(asked) < 6 and i < MAX_QUESTIONS:
                a["done"] = False  # v2: no early stop until every domain has been asked about
            steps.append(a)
            if a.get("done") or i == MAX_QUESTIONS:
                break
            q = a["next_question"]["text"]
            ans = client_answer(client, c, q, turns)
            turns.append({"question": q, "domain": a["next_question"]["domain"],
                          "why": a["next_question"]["why"], "answer": ans})
            print(f"  {c['id']} Q{i+1} [{a['next_question']['domain']}]")
            time.sleep(0.3)
        if version != "v1":  # v2: a dedicated final step so every interview ends with a kickoff plan
            final = assess(client, c["profile"], c["contact_role"], turns, version=version, finalize=True)
            u = final.pop("_usage"); usage["input"] += u["input"]; usage["output"] += u["output"]
            final["done"] = True
            steps[-1] = final if steps[-1].get("done") else steps[-1]
            if steps[-1] is not final:
                steps.append(final)
        sessions.append({"client_id": c["id"], "name": c["name"], "profile": c["profile"],
                         "contact_role": c["contact_role"], "turns": turns, "steps": steps})
        print(f"{c['name']}: {len(turns)} questions")
    out = Path(f"data/sessions_{version}{tag}.json")
    out.write_text(json.dumps({"version": version, "model": "claude-haiku-5-5",
                               "copilot_tokens": usage, "sessions": sessions}, indent=1))
    print(f"Saved {out}. Copilot tokens: {usage}")


if __name__ == "__main__":
    version = sys.argv[1] if len(sys.argv) > 1 else "v3"
    if len(sys.argv) > 2 and sys.argv[2] == "holdout":
        run(version, "data/holdout_clients.json", "_holdout")
    else:
        run(version)
