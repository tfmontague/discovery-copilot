# Implementation Discovery Copilot

**An adaptive discovery interview that surfaces implementation risks before kickoff, not after.**

| | |
| --- | --- |
| **Role** | Product manager (solo build with AI assistance) |
| **Timeline** | December 2026, about one day |
| **AI technique** | Conversational LLM with structured output (tool calling), evaluated with simulated clients and an LLM judge |
| **Tools** | Claude Haiku 5.5 (copilot), Claude Sonnet 5.5 (simulated clients, judge), Python, Streamlit |
| **Links** | [Try it](https://portfolio.lean6.org/projects/discovery-copilot-demo.html) · [Live app](https://discovery-copilot.streamlit.app/) · [PRD](prd.md) · [Code](https://github.com/tfmontague/discovery-copilot) · [Full case study](https://github.com/tfmontague/discovery-copilot/blob/main/docs/case-study.md) |

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## Summary

- **Problem:** discovery calls for new enterprise software clients depend on who runs them, and the risks that derail go-lives (no real project owner, a go-live in the client's busiest season, a system that can't integrate) often surface after kickoff.
- **Solution:** a copilot that asks one adaptive question at a time, scores risk in six domains with the client's own words as evidence, and ends with top risks and a draft 30-day kickoff plan for the implementation lead to review.
- **Result (evaluation on invented clients):** v3 found 11 of 11 planted risks on the clients used for tuning, but only 5 of 6 on held-out clients, the same as v1. What improved for real: every interview finished and every one produced a kickoff plan (v1: 0 of 5).

## Roadmap highlights

The project began in **Discover & Define**, with the observation that discovery quality depends on who runs the call, and that the risks that derail go-lives are the ones clients don't volunteer. The goal was to surface those risks consistently, with evidence.

In the **Decide** phase, an adaptive interview beat a static questionnaire and a notes summarizer, because risks are missed in the asking, not the summarizing.

During **Develop**, I built a copilot that asks one question at a time and scores six risk domains through a structured tool call, and simulated clients with hidden fact sheets made it possible to measure what it found.

For **Launch**, the plan is a one-quarter pilot on two implementation teams with a lead on every call, gated on held-out recall and zero unsupported claims.

When it came to **Measure**, v3 found 11 of 11 planted risks on the tuning clients and produced every kickoff plan, and the judge model gave identical verdicts across three runs (evaluation).

Finally, in **Iterate**, held-out clients showed that the recall gain came from tuning to the test (5 of 6 for both v1 and v3), so the improvement I report is reliability: complete interviews and kickoff plans.

## Discover & Define

### Problem and opportunity

Implementation leads at B2B software vendors run discovery with each new client: scope, integrations, data, people, timeline, readiness. Experienced leads know what clients don't volunteer, such as a go-live date picked for a board's fiscal year, or a "project lead" who has a few hours a week. Newer leads ask the obvious questions and miss those. The cost shows up later as change requests and slipped dates.

A questionnaire makes discovery consistent but can't follow up. When a client says "we're targeting October 1", the valuable question is "does that overlap your busy season?", and that depends on the answer before it. That follow-up is what an LLM adds.

### Discovery

**Method:** simulated. I drew on my experience leading client implementations to write the personas and three invented clients, each with a hidden fact sheet and 3 to 4 planted risks. No real clients or internal material were used.

**Personas:** Maya, an implementation lead who wants every kickoff to start with the real risks; Andre, a new project manager who doesn't yet know what to probe; and the client's own lead, who is tired of repeated, unordered questions.

**Insights:**
1. The risks that matter are rarely in the first answer. In the Brightwater interview, the flu-season conflict only came out when the copilot asked whether October 1 overlapped the busy season.
2. A score with no evidence doesn't get trusted. That made "evidence from the client's words" a requirement on every domain score.
3. Coverage beats depth in a first call. This came from v1's failures (see Iterate).

**What changed the first idea:** I started with "summarize discovery notes". It was dropped because a summarizer can only report what was asked; the gap is in the asking.

### Goals and success criteria

**Problem statement:** implementation leads need a consistent way to surface the risks a client won't volunteer, before kickoff.

| Goal | Measure |
| --- | --- |
| Find the risks a skilled lead would | Planted-risk recall on held-out clients ≥ previous version |
| Every interview produces a usable output | 100% of interviews end with top risks and a kickoff plan |
| Every score is traceable | Zero unsupported claims in human spot checks |

**Out of scope:** talking to clients without a person present; writing the statement of work; storing client data.

## Decide

### Options and decision

| Option | Value | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| Static questionnaire (no AI) | Medium | Low | Can't follow up | Rejected; its areas became the six domains |
| Summarize call notes with an LLM | Medium | Low | Only reports what was asked | Rejected |
| **Adaptive interview + structured risk scoring** | High | Medium | Misses or invents risks | **Chosen** |
| Autonomous client-facing agent | High | High | Client-facing errors | Later, if accuracy holds |

The deciding reason: only the adaptive interview changes *what gets asked*, and a person still reviews everything.

### Requirements

1. One question at a time, tagged with a domain and a reason (Given any answer, when the copilot responds, then it returns exactly one next question with a domain and a "why").
2. All six domains scored 1 to 5 with confidence and evidence; unknown domains show low confidence rather than a guess.
3. Final output: 3 to 5 top risks with mitigations, and a kickoff plan with week and owner role.

**AI quality bar:** held-out recall no worse than the previous version, and 100% completed interviews. Full requirements are in the [PRD](prd.md).

## Develop

### Design

Flow: describe the client → answer questions → the risk panel updates after each answer → summary, kickoff plan and Markdown export.

![Demo mode: the interview on the left, risk by domain with evidence on the right](images/demo-overview.png)
*Demo mode replays a saved interview. Each domain shows risk, confidence and the evidence behind it.*

![Final summary with top risks and mitigations](images/demo-summary.png)
*After eight questions: top risks with mitigations. The October 1 go-live and flu-season conflict is rated high only because the client confirmed it.*

**AI experience choices:**
- Low-confidence domains are shown as faded bars, so "not discussed yet" doesn't look like "low risk".
- Each question shows why it's being asked, which helps a newer lead learn what to probe.
- The lead can finish early at any point and still get a summary.

### Build

```mermaid
flowchart LR
  A[Client profile + answers] --> B[Copilot: Haiku, forced tool call]
  B --> C[Domain scores, top risks, next question, kickoff plan]
  C --> D[Streamlit app / site replay]
  E[Simulated client: Sonnet + hidden fact sheet] -->|answers| B
  C --> F[Judge: Sonnet checks planted risks]
```

- **Synthetic data:** five invented organizations (a community health network, a distributor, a university, a senior-living operator and a credit union), each with a fact sheet the simulated client draws from only when asked. 17 planted risks in total.
- **Model approach:** Haiku with a forced `update_discovery` tool call, so every step returns valid structure. Sonnet plays the client and the judge.
- **Alternative tried:** letting the copilot decide when it was done. It stopped after 4 or 5 questions, so v2 required all domains to be asked first.

| Run (evaluation results) | Planted risks found | Avg. questions | Kickoff plans |
| --- | --- | --- | --- |
| v1, original 3 clients | 7 of 11 | 5.3 | 0 of 3 |
| v2, original 3 clients | 8 of 11 | 6.7 | 0 of 3 |
| v3, original 3 clients | 11 of 11 | 8.0 | 3 of 3 |
| v1, 2 held-out clients | 5 of 6 | 6.0 | 0 of 2 |
| v3, 2 held-out clients | 5 of 6 | 8.0 | 2 of 2 |

## Launch

**Pilot:** run it on two implementation teams for one quarter, with the lead on every call. Gates: held-out recall at least matching the current version, and no unsupported claims in spot checks, before each wider step.

**Customer pitch:** "Your kickoff starts with the risks already on the table." **Main objection:** "Will it ask my client strange questions?" The answer: the lead sees each question and its reason first and decides whether to ask it.

**Enablement:** a 20-minute walkthrough using demo replays, showing how to challenge a score using its evidence.

## Measure

| Type | Metric | Target |
| --- | --- | --- |
| North star | Risks found after kickoff that discovery should have caught | Down 50% in pilot |
| Adoption | Share of discovery calls run with the copilot | 70% of pilot teams |
| AI quality | Held-out planted-risk recall | ≥ previous version (v3: 5 of 6, evaluation) |
| Guardrail | Unsupported claims in spot checks | Zero |

**Experiment:** two pilot teams compared with two teams working as they do today, measuring post-kickoff risks and change requests. No real-world results yet; all numbers above are evaluations on invented clients.

## Responsible AI

1. **A missed risk gets trusted.** The summary is labeled as a draft, and the lead owns it.
2. **An invented risk.** Every score must cite what the client said, and spot checks look for unsupported claims.
3. **A misleading metric.** This happened: v3's perfect score came from tuning to the test clients. Every release is now also reported on held-out clients.

Live mode asks users to enter invented details only and stores nothing. Model card: see the Responsible AI Evaluation Kit.

## Iterate

| Version | What changed | Why (evidence) | Result |
| --- | --- | --- | --- |
| v1 | First prompt | Baseline | 7 of 11; Northgate got 3 of 5 questions on stakeholders; Riverbend stopped after 4; no kickoff plans |
| v2 | Breadth first, checklist of what clients don't volunteer, no early stop, a final summary step | v1 went deep and stopped early | 8 of 11; still no kickoff plans |
| v3 | Output limit 1,500 → 3,500 tokens; shorter evidence | Responses were being cut off (stop reason: max_tokens), dropping the plan and sometimes the next question | 11 of 11 on original clients, 5 of 6 held-out (same as v1), 5 of 5 kickoff plans |

**Judge check (Responsible AI Evaluation Kit):** re-judging the same saved v3 interviews 3 times gave identical verdicts every time (11 of 11 and 5 of 6), so the judge is consistent. Whether it is *right* is a human question: I'm spot-checking all 17 of its verdicts by hand. [Peppa: add your agreement rate here, e.g. "I agreed with 16 of 17".]

**Next cycle:** add held-out clients, and test whether fewer questions with better follow-ups keep recall.

## Retrospective

**What worked:** planting risks in hidden fact sheets made "did it find what matters?" measurable within hours.

**What I'd change:** I wrote the held-out clients after tuning, which is when I discovered the overfitting. Next time, I'd write them before the first prompt.

**Next iterations:** a second human reviewer for the judge; a prep mode the lead uses before the call; weighting domains by client type.

## How I used AI to build this

- **Stages:** Claude drafted the client fact sheets, prompts, simulator and judge; I chose the domains and the planted risks and reviewed every interview.
- **A prompt that held up:** "Ask breadth first: cover every domain before going deep on any one. Clients rarely volunteer busy seasons, sponsor changes or part-time project leads; ask." Most of it was kept in v2.
- **Where I overrode AI:** the first summary of v3 called it a success at 100%. I asked for held-out clients, which showed the gain didn't generalize, and I changed the story to reliability.
- **Time:** about 4 hours (estimate), versus an estimated 2 days without AI.
