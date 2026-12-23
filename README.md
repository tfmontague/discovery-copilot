# Implementation Discovery Copilot

An AI-guided discovery interview for a new enterprise software client. It asks one question at a time, scores implementation risk across six domains as it learns, and ends with the top risks and a draft 30-day kickoff plan. A person reviews everything before it is used.

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

| | |
| --- | --- |
| **AI technique** | Conversational LLM with structured output (tool calling) |
| **Demo** | [Live app](https://portfolio.lean6.org/app/discovery-copilot/) on the portfolio (saved results, never sleeps) · [Streamlit app](https://discovery-copilot.streamlit.app/) to run your own interview (capped live mode) |
| **Case study** | [docs/case-study.md](docs/case-study.md) |
| **PRD** | [docs/prd.md](docs/prd.md) |

## How it works

- `copilot.py`: prompts (v1, v2, v3) and the `update_discovery` tool schema. Each step returns risk by domain with evidence, top risks, the next question and, at the end, a kickoff plan.
- `run_sessions.py`: runs simulated interviews. A second model plays each invented client from a hidden fact sheet (`data/clients.json`) and only reveals what the questions uncover.
- `evaluate.py`: a judge model checks how many planted risks the copilot's final assessment identified.
- `app.py`: Streamlit app. Demo mode replays saved interviews (no API calls); live mode is capped at 10 model calls per session.

## Results (evaluation on invented clients)

| Run | Planted risks found | Avg. questions | Kickoff plans |
| --- | --- | --- | --- |
| v1, original 3 clients | 7 of 11 | 5.3 | 0 of 3 |
| v2, original 3 clients | 8 of 11 | 6.7 | 0 of 3 |
| v3, original 3 clients | 11 of 11 | 8.0 | 3 of 3 |
| v1, 2 held-out clients | 5 of 6 | 6.0 | 0 of 2 |
| v3, 2 held-out clients | 5 of 6 | 8.0 | 2 of 2 |

v3's perfect score on the original clients partly reflects tuning to them. On held-out clients written afterwards, recall matched v1, but v3 completed every interview and produced every kickoff plan. Details in the case study.

## Run it

```bash
pip install -r requirements.txt anthropic
# put ANTHROPIC_API_KEY = "..." in .streamlit/secrets.toml (git-ignored)
python run_sessions.py v3          # or: python run_sessions.py v3 holdout
python evaluate.py v3
streamlit run app.py
```

Models: `claude-haiku-5-5` for the copilot (and live mode), `claude-sonnet-5-5` for the simulated clients and the judge.
