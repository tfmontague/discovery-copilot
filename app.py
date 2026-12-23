"""Implementation Discovery Copilot: Streamlit demo.

Demo mode replays saved interviews (no API calls). Live mode runs the copilot
on your own answers, capped per session to control cost.
Run locally:  streamlit run app.py
"""
import json
from pathlib import Path

import streamlit as st

from copilot import DOMAINS, MAX_QUESTIONS, assess

DISCLAIMER = ("Independent portfolio project built with synthetic data. "
              "Not affiliated with or endorsed by any employer or client.")
LIVE_CAP = 10           # model calls per browser session (one interview = up to 9)
MAX_ANSWER = 1200       # characters per answer
MAX_PROFILE = 600
HERE = Path(__file__).parent
RISK_COLORS = {1: "#2EC4B6", 2: "#98B9F2", 3: "#6F9CEB", 4: "#0F9ED5", 5: "#918EF4"}

from site_header import site_header  # noqa: E402

st.set_page_config(page_title="Implementation Discovery Copilot", page_icon=str(Path(__file__).parent / "static" / "favicon.png"), layout="wide")


@st.cache_data
def load_sessions():
    out = []
    for f, label in [("sessions_v3.json", ""), ("sessions_v3_holdout.json", " (held-out test)")]:
        p = HERE / "data" / f
        if p.exists():
            for s in json.loads(p.read_text())["sessions"]:
                s["label"] = s["name"] + label
                out.append(s)
    return out


@st.cache_data
def load_eval():
    p = HERE / "docs" / "evaluation.json"
    return json.loads(p.read_text()) if p.exists() else None


def risk_panel(a, final=False):
    scores = {d["domain"]: d for d in a.get("domain_scores", [])}
    st.markdown("##### Risk by domain")
    for dom in DOMAINS:
        d = scores.get(dom, {"risk": 3, "confidence": "low", "evidence": "Not discussed yet."})
        r = int(d.get("risk", 3))
        conf = d.get("confidence", "low")
        st.markdown(
            f"<div style='margin:6px 0 2px;display:flex;justify-content:space-between;font-size:14px'>"
            f"<b>{dom}</b><span style='opacity:.75'>risk {r}/5 · {conf} confidence</span></div>"
            f"<div style='background:#13204A;border-radius:6px;height:10px'>"
            f"<div style='width:{r*20}%;height:10px;border-radius:6px;background:{RISK_COLORS[r]};"
            f"opacity:{1 if conf != 'low' else .45}'></div></div>"
            f"<div style='font-size:13px;opacity:.7;margin-top:3px'>{d.get('evidence','')}</div>",
            unsafe_allow_html=True)
    tops = a.get("top_risks") or []
    if tops:
        st.markdown("##### Top risks")
        for t in tops:
            sev = t.get("severity", "medium")
            icon = {"high": "🔴", "medium": "🟠", "low": "🟢"}.get(sev, "🟠")
            st.markdown(f"{icon} **{t.get('risk','')}**  \n<span style='opacity:.7;font-size:13px'>"
                        f"{t.get('domain','')} · Mitigation: {t.get('mitigation','')}</span>",
                        unsafe_allow_html=True)
    plan = a.get("kickoff_plan") or []
    if final and plan:
        st.markdown("##### Draft kickoff plan (first 30 days)")
        st.table([{"When": p.get("week", ""), "Action": p.get("action", ""), "Owner": p.get("owner", "")} for p in plan])


def to_markdown(name, turns, a):
    lines = [f"# Discovery summary: {name}", "", f"> {DISCLAIMER}", "", "## Top risks"]
    lines += [f"- **{t['risk']}** ({t['domain']}, {t['severity']}). Mitigation: {t['mitigation']}" for t in a.get("top_risks", [])]
    lines += ["", "## Risk by domain", "| Domain | Risk | Confidence | Evidence |", "| --- | --- | --- | --- |"]
    lines += [f"| {d['domain']} | {d['risk']}/5 | {d['confidence']} | {d['evidence']} |" for d in a.get("domain_scores", [])]
    if a.get("kickoff_plan"):
        lines += ["", "## Draft kickoff plan", "| When | Action | Owner |", "| --- | --- | --- |"]
        lines += [f"| {p['week']} | {p['action']} | {p['owner']} |" for p in a["kickoff_plan"]]
    lines += ["", "## Interview"] + [f"**Q{i+1}.** {t['question']}\n\n{t['answer']}\n" for i, t in enumerate(turns)]
    return "\n".join(lines)


# ---------- layout ----------
site_header()
st.caption(DISCLAIMER)
st.title("Implementation Discovery Copilot")
st.write("An AI-guided discovery interview for a new enterprise software client. It asks one "
         "question at a time, scores risk across six domains as it learns, and ends with the "
         "top risks and a draft kickoff plan. A person reviews everything before it is used.")

mode = st.radio("Mode", ["Demo: replay a saved interview", "Live: try it with your own answers"], index=1,
                horizontal=True, label_visibility="collapsed")

if mode.startswith("Demo"):
    sessions = load_sessions()
    pick = st.selectbox("Client (invented)", [s["label"] for s in sessions])
    s = next(x for x in sessions if x["label"] == pick)
    n = len(s["turns"])
    step = st.slider("Interview progress: questions answered", 0, n, n)
    a = s["steps"][min(step, len(s["steps"]) - 1)] if step < n else s["steps"][-1]
    st.caption(f"{s['profile']} Interviewee: {s['contact_role']}. Answers come from a simulated client "
               "with a hidden fact sheet; the copilot only knows what the answers reveal.")
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown("##### Interview")
        for i, t in enumerate(s["turns"][:step]):
            with st.chat_message("assistant"):
                st.markdown(f"**Q{i+1}** · _{t['domain']}_  \n{t['question']}")
            with st.chat_message("user"):
                st.markdown(t["answer"])
        if step < n:
            nq = s["steps"][step].get("next_question") or {}
            if nq:
                with st.chat_message("assistant"):
                    st.markdown(f"**Next question** · _{nq.get('domain','')}_  \n{nq.get('text','')}")
                    st.caption(f"Why: {nq.get('why','')}")
    with right:
        risk_panel(a, final=step == n)
        if step == n:
            st.download_button("Download summary (Markdown)", to_markdown(s["name"], s["turns"], a),
                               file_name=f"discovery-{s['client_id']}.md")

else:
    ss = st.session_state
    ss.setdefault("calls", 0); ss.setdefault("turns", []); ss.setdefault("a", None); ss.setdefault("started", False)
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # no secrets file: live mode is simply off
        key = None
    if not key:
        st.info("Live mode is not configured here. Try the demo mode above.")
        st.stop()
    if not ss.started:
        with st.form("start"):
            profile = st.text_area("Describe the client organization and what they are implementing",
                                   "Regional hospital network with 3 hospitals implementing a new nurse scheduling platform.",
                                   max_chars=MAX_PROFILE)
            role = st.text_input("Your role", "Director of Nursing Operations", max_chars=80)
            go = st.form_submit_button("Start discovery")
        st.caption("Please use invented details only; do not enter real patient, employee or company data.")
        if go:
            ss.profile, ss.role, ss.started = profile.strip(), role.strip(), True
            st.rerun()
        st.stop()

    def step(finalize=False):
        if ss.calls >= LIVE_CAP:
            st.warning("You've reached this session's limit for live AI calls. Switch to demo mode to see full interviews.")
            return
        try:
            import anthropic
            with st.spinner("Thinking..."):
                ss.a = assess(anthropic.Anthropic(api_key=key), ss.profile, ss.role, ss.turns,
                              version="v3", finalize=finalize)
                ss.a.pop("_usage", None)
            ss.calls += 1
        except Exception:
            st.error("The AI service didn't respond. Please try again, or use demo mode.")

    if ss.a is None:
        step()
    left, right = st.columns([1.1, 1])
    with left:
        for i, t in enumerate(ss.turns):
            with st.chat_message("assistant"):
                st.markdown(f"**Q{i+1}** · _{t['domain']}_  \n{t['question']}")
            with st.chat_message("user"):
                st.markdown(t["answer"])
        done = ss.a and (ss.a.get("done") or len(ss.turns) >= MAX_QUESTIONS)
        if ss.a and not done:
            nq = ss.a.get("next_question") or {}
            with st.chat_message("assistant"):
                st.markdown(f"**Q{len(ss.turns)+1}** · _{nq.get('domain','')}_  \n{nq.get('text','')}")
            ans = st.chat_input("Your answer", max_chars=MAX_ANSWER)
            if ans:
                ss.turns.append({"question": nq.get("text", ""), "domain": nq.get("domain", ""), "answer": ans})
                final = len(ss.turns) >= MAX_QUESTIONS
                step(finalize=final)
                st.rerun()
            if ss.turns and st.button("Finish and summarize now"):
                step(finalize=True); ss.a["done"] = True; st.rerun()
        st.caption(f"Live AI calls used this session: {ss.calls} of {LIVE_CAP}.")
        if st.button("Start over"):
            for k in ["turns", "a", "started"]:
                ss.pop(k, None)
            st.rerun()
    with right:
        if ss.a:
            risk_panel(ss.a, final=bool(done))
            if done:
                st.download_button("Download summary (Markdown)", to_markdown("Your client", ss.turns, ss.a),
                                   file_name="discovery-summary.md")

ev = load_eval()
if ev:
    with st.expander("How well does it work? (evaluation on invented clients)"):
        st.table([{"Run": r["run"], "Planted risks found": f"{r['found']} of {r['planted']}",
                   "Avg. questions": r["avg_questions"], "Kickoff plans": f"{r['kickoff_plans']} of {r['clients']}"}
                  for r in ev["runs"]])
        st.caption("Each invented client has hidden risks a skilled implementation lead should uncover. "
                   "v3's perfect score on the original clients partly reflects tuning to them; on two "
                   "held-out clients it matches v1 (5 of 6) but completes every interview and kickoff plan.")
st.divider()
st.caption(DISCLAIMER + " Built by Topaz Montague · [Portfolio](https://portfolio.lean6.org)")
