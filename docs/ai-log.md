# How I used AI

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

- **Discover & Define:** Claude drafted three invented clients with hidden fact sheets; I chose the six domains and wrote which risks to plant.
- **Develop:** Claude wrote `copilot.py` (tool schema, prompts), the simulator and the judge. Problems found along the way: Sonnet 5.5 returns thinking blocks first and rejects forced tool choice, so the scripts read blocks by type and the judge is told to call the tool.
- **Measure:** v1 7/11 → v2 8/11 → v3 11/11 on the original clients (evaluation). v3's fix was a token limit, found by checking the stop reason rather than changing the prompt again.
- **Override:** the 11/11 looked too good. Two held-out clients scored 5/6 for both v1 and v3, so the case study reports reliability (complete interviews and kickoff plans) as the real gain.
- **Launch:** Streamlit app with demo replay (no API cost) and a live mode capped at 10 calls per session on the demo key.
