# Project progress and evidence

[Overview](../README.md) · [Phase chart](ROADMAP.md) · [Architecture](ARCHITECTURE.md)

**Phase 0 · Documentation review pending**

## Mac validation

- Renamed and cloned [multilingual-ai-claims-platform](https://github.com/Idineshs/multilingual-ai-claims-platform). Verified a clean main branch and the remote annotated tag [v1.0.0](https://github.com/Idineshs/multilingual-ai-claims-platform/tree/v1.0.0) pointing to `066b4aa5481eb2346c2c193c3fc8abcdae52b46b`, matching the reviewed archive.
- Verified Python 3.11.0, Git 2.39.5 and Ollama 0.40.24. Qwen2.5 7B was installed (4.7 GB) with no models running. Disabled a stale Homebrew startup entry. Homebrew remains unavailable.
- Installed V1 dependencies in a virtual environment. The first suite run had three passes and one Streamlit queue timeout after the three-second interaction limit. The isolated queue test passed in 0.761 seconds. The full rerun passed all four tests in **1.293 seconds** without code changes. The cause of the timeout remains unconfirmed.
- Manually verified the Streamlit offline example. The predefined Spanish report and English translation appeared in the draft. No injury was reported, driveability remained unknown and the app displayed REVIEW, a follow-up prompt and one queue entry.

## Verified V1 results

Linux cloud environment, isolated Python 3.12 environment. The full offline suite ran in **2.455 seconds**. This is test runtime, not AI response latency.

| Test | Result | What it established |
|---|---|---|
| test_priorities | Pass | All nine combinations of injury and vehicle status produced the expected priority |
| test_invalid | Pass | Pydantic rejected an invalid injury status |
| test_voice_chain | Pass | Two mocked Gemini responses produced the expected draft |
| test_queue | Pass | The Streamlit example showed REVIEW and the queue cleared |

| Dependency | Allowed in V1 | Tested version |
|---|---|---|
| Streamlit | >=1.52,<2 | 1.69.0 |
| Pydantic | >=2.10,<3 | 2.14.4 |
| python-dotenv | >=1,<2 | 1.2.5 |
| google-genai | >=1.30,<2 | 1.75.0 |

GitHub Actions is configured for Python 3.12. The local cloud run does not establish a hosted CI result. The mocked test needs the Gemini SDK even though offline use requires no key.

**Unmeasured** — live microphone accuracy, translation quality, real model latency, Mac memory pressure, concurrent calls and recovery under load. No production readiness or compliance assessment has been completed.

## Review findings

The original README referenced a missing environment template. The revised guide explains local configuration directly. The old architecture document mentioned a separate microphone package and damage extraction. V1 uses Streamlit's built-in audio input and has no separate damage field. The revised diagrams reflect the code.

## Handover for the next contributor

Review the documentation on the docs/v2-project-planning branch before merging. Keep v1.0.0 as the baseline. The next engineering experiment compares local text models with identical synthetic inputs. Run one model at a time. The first question is how reliably each model preserves unknown safety answers.

For each completed phase, append the commit, what changed, the technology choice, data flow, problem and fix, measured results, screenshot, remaining limitations and next step. Include an interview demonstration and a CV statement supported by the evidence.

**V1 demonstration** — load the Spanish fixture, explain why a missing driveability answer produces REVIEW, then show the nine-case priority test. The example demonstrates deterministic triage and preservation of uncertainty. It cannot demonstrate live translation quality.

© Dinesan Salimkumar. All rights reserved for original contributions.
