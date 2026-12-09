# PRD: Implementation Discovery Copilot

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## 1. Document information

| Field | Value |
| --- | --- |
| Product | Implementation Discovery Copilot |
| Author | Topaz Montague |
| Status | Approved for prototype |
| Version | 1.0 |
| Last updated | December 9, 2026 |
| Related | [Case study](case-study.md) · [Evaluation summary](evaluation.json) · [Code](../) |

## 2. Summary

Discovery calls for new enterprise software clients vary with whoever runs them, and the risks that sink go-lives (no project owner, a go-live in the client's busy season, an integration the client's systems can't support) often surface weeks after kickoff. The copilot runs a structured, adaptive interview with the client's implementation lead, scores risk in six domains as it goes, and hands the implementation lead a risk summary and a draft 30-day kickoff plan to review.

## 3. Problem statement

- **Who:** implementation leads and project managers at a B2B software vendor, onboarding new enterprise clients.
- **Evidence (simulated discovery, drawn from the author's experience running client implementations):** discovery quality depends on the individual; experienced leads ask about busy seasons, sponsor stability and system limits, newer ones often don't. Clients rarely volunteer these risks unprompted.
- **Cost of doing nothing:** risks found after kickoff turn into change requests, slipped dates and escalations.

## 4. Goals and non-goals

**Goals** (each tied to a metric in section 12)
- G1. Surface the risks a skilled implementation lead would find, consistently, whoever runs the call.
- G2. Every completed interview ends with a usable risk summary and kickoff plan.
- G3. Every score is traceable to something the client said.

**Non-goals**
- Replacing the implementation lead's judgment or talking to clients without a person present.
- Writing the statement of work or project plan.
- Storing client data (the prototype keeps nothing between sessions).

## 5. Users and personas

| Persona | Role | Goal | Pain point | Decision they make |
| --- | --- | --- | --- | --- |
| Maya | Implementation lead | Start every project with the real risks on the table | Discovery depends on remembering the right questions | What to escalate and plan for at kickoff |
| Andre | New project manager | Run discovery as well as a veteran | Doesn't yet know what clients won't volunteer | Which follow-ups to ask |
| Client implementation lead | Customer | A smooth go-live | Gets asked the same questions repeatedly, in no clear order | What to commit internally |

## 6. User stories

- US-1. As Maya, I want the copilot to propose the next best question, so that I cover every risk area without a script. Priority: Must
- US-2. As Maya, I want to see risk by domain update after each answer, with the client's words as evidence, so that I can trust and challenge the scores. Priority: Must
- US-3. As Maya, I want a summary of top risks and a draft kickoff plan at the end, so that I can open the kickoff meeting with them. Priority: Must
- US-4. As Andre, I want to know why each question is being asked, so that I learn what experienced leads look for. Priority: Should
- US-5. As Maya, I want to export the summary, so that I can share it with my team. Priority: Should

## 7. Decision record

| Option | Value to users | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| A. Static discovery questionnaire (no AI) | Medium: consistent | Low | Can't adapt; clients skim long forms | Rejected; its question areas became the six domains |
| B. LLM that summarizes call notes afterwards | Medium | Low | Finds nothing that wasn't asked | Rejected: risks are missed in the asking, not the summarizing |
| C. Adaptive interview with structured risk scoring | High | Medium | Model may miss or invent risks | **Chosen**: addresses the root cause (what gets asked), with evidence for every score and a person reviewing |
| D. Fully autonomous agent that interviews clients directly | High | High | Client-facing errors, trust | Out of scope; revisit after the assisted version proves accurate |

- **Criteria, in order:** finds risks that would otherwise be missed; every claim traceable to the client's words; safe to put in front of a client with a person present.
- **What would reopen this decision:** recall on new held-out clients below a questionnaire baseline, or leads ignoring the suggested questions.

## 8. Functional requirements

| ID | Requirement | Story | Priority | Acceptance criteria |
| --- | --- | --- | --- | --- |
| FR-1 | Ask one adaptive question at a time | US-1 | Must | Given any answer, when the copilot responds, then it returns exactly one next question tagged with a domain and a reason |
| FR-2 | Cover every domain | US-1 | Must | Given an 8-question interview, then at least 5 of the 6 domains have been asked about |
| FR-3 | Score six domains with evidence | US-2 | Must | Given each answer, then all six domains have a 1 to 5 score, a confidence level and evidence quoting or paraphrasing the client; undiscussed domains show 3 with low confidence |
| FR-4 | Final summary and kickoff plan | US-3 | Must | Given the interview ends, then the output includes 3 to 5 top risks with mitigations and a kickoff plan of 4 to 6 actions with week and owner role |
| FR-5 | Explain each question | US-4 | Should | Given a next question, then a one-line "why" is shown with it |
| FR-6 | Export | US-5 | Should | Given a finished interview, when the user clicks Download, then a Markdown file with risks, scores, plan and transcript is saved |

## 9. AI requirements

| Area | Requirement |
| --- | --- |
| Approach | Claude Haiku with a forced tool call (`update_discovery`) so every step returns valid structured output |
| Inputs and outputs | In: client profile, role, interview so far. Out: domain scores with evidence, top risks, next question with reason, done flag, kickoff plan |
| Data | No training data. Evaluation uses 5 invented clients with hidden fact sheets and 17 planted risks (`data/`) |
| Quality bar | Planted-risk recall on held-out clients at least equal to the previous version; 100% of interviews complete with a kickoff plan |
| Explainability | Every score carries the client's words as evidence; every question carries a reason |
| Human in the loop | The implementation lead runs the call, reviews all output, and decides what goes to the client |
| Fallback | Malformed fields are parsed or the step retried once; on API failure the app says so and keeps the last assessment; demo mode always works |
| Speed and cost | One model call per answer; an estimated 40,000 to 50,000 tokens per full interview (about $0.05 with Haiku; estimate). Live mode capped at 10 calls per session; provider spend limit on the demo key |
| Evaluation | `run_sessions.py` + `evaluate.py`: simulated interviews scored by a judge model; rerun on every prompt change, always including held-out clients |

## 10. Non-functional requirements

- **Privacy and security:** prototype stores nothing; users are told to enter invented details only. API key held in Streamlit secrets.
- **Accessibility:** risk shown as numbers and words as well as colored bars.
- **Performance:** each step returns in under 15 seconds.
- **Compliance awareness:** real deployment would need a data processing agreement, retention rules and client consent to AI assistance on calls.

## 11. User experience

- **Flow:** describe client → copilot asks Q1 → answer → risk panel updates → repeat up to 8 questions or "Finish now" → summary, kickoff plan, download.
- **States:** first use (prefilled example profile); thinking (spinner); low confidence (faded bars); error (message, last assessment kept); cap reached (prompt to use demo mode).

## 12. Success metrics

| Type | Metric | Baseline | Target |
| --- | --- | --- | --- |
| North star | Risks found after kickoff that discovery should have caught | Not measured today | Down 50% in pilot |
| Adoption | Share of new-client discovery calls run with the copilot | 0% | 70% in pilot teams |
| AI quality | Planted-risk recall on held-out clients | v1: 5 of 6 (evaluation) | At least v1; v3: 5 of 6 |
| AI quality | Interviews ending with a kickoff plan | v1: 0 of 5 (evaluation) | 100%; v3: 5 of 5 |
| Guardrail | Unsupported claims (scores without client evidence) found in review | n/a | Zero in spot checks |

## 13. Experiment and rollout plan

- **Hypothesis:** if leads run discovery with the copilot, risks surfacing after kickoff fall by half without longer calls.
- **Design:** 2 implementation teams use it on all new clients for one quarter; 2 teams continue as today. Compare post-kickoff risk counts and change requests.
- **Rollout:** internal dry runs on past projects → pilot teams with a person on every call → all teams → consider client-facing self-serve intake.

## 14. Risks and responsible AI

| Risk | Who could be harmed | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| Model misses a risk and the team trusts the summary | Client, project team | Medium | High | Lead reviews everything; summary labeled as a draft; held-out evaluation each release | Product manager |
| Model invents a risk not said by the client | Client relationship | Low | Medium | Evidence required per score; guardrail spot checks | Product manager |
| Evaluation overfits to known test clients | Everyone relying on the metric | Happened in v2/v3 | High | Held-out clients written after each change; report both | Product manager |
| Client data entered into a third-party AI service | Client | Medium | High | Prototype: invented data only; production: DPA, retention limits, consent | Security lead |

## 15. Dependencies and assumptions

- A capable, low-cost model with reliable tool calling.
- Implementation leads willing to let a tool suggest questions.
- Simulated clients are a reasonable stand-in for early testing; real calls are needed before launch.

## 16. Open questions

- [ ] Should the copilot run live during the call, or as a prep tool the lead uses beforehand?
- [ ] How many questions is the right length for a first call: 8, or fewer with a follow-up?
- [ ] Which domains matter most for our client mix, and should scoring be weighted?

## 17. Milestones

| Milestone | Exit criteria | Target date |
| --- | --- | --- |
| Prototype and evaluation | v3 evaluated on original and held-out clients | Dec 9, 2026 |
| Demo live | Streamlit app and instant replay published | Dec 9, 2026 |

## 18. Iteration plan and log

- **Cadence:** rerun the evaluation on every prompt or model change; add new held-out clients each cycle so the test can't be memorized.
- **What gets revisited:** the decision (section 7) if held-out recall drops below a questionnaire baseline.

| Version | Date | Change | Evidence | Result |
| --- | --- | --- | --- | --- |
| v1 | Dec 9, 2026 | First prompt: one question at a time, six domains | 7 of 11 planted risks; interviews stopped early; no kickoff plans | Depth over breadth: 3 of 5 Northgate questions on one topic |
| v2 | Dec 9, 2026 | Breadth first; checklist of what clients don't volunteer; no early stop; final step for the plan | 8 of 11; still no kickoff plans | Output was being cut off at the token limit (confirmed: stop reason max_tokens) |
| v3 | Dec 9, 2026 | Output limit 1,500 → 3,500; shorter evidence | 11 of 11 on original clients; 5 of 6 on held-out (same as v1); 5 of 5 kickoff plans | Recall gain didn't generalize; reliability did. Adopted |

All results are evaluations on invented clients.

## 19. Appendix

- Prompts: `copilot.py` (`PROMPTS["v1"]`, `["v2"]`, `["v3"]`)
- Clients and planted risks: `data/clients.json`, `data/holdout_clients.json`
- Raw interviews and judgements: `data/sessions_*.json`, `data/eval_*.json`
- Models: copilot `claude-haiku-5-5`; simulated client and judge `claude-sonnet-5-5`
