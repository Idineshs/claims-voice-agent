# Project progress and evidence

[Overview](../README.md) · [Phase chart](ROADMAP.md) · [Architecture](ARCHITECTURE.md)

**Phase 4 · Speech input and evaluation**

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

## Phase 1 · Model evaluation and safety routing

Phase 0 documentation merged in [PR #3](https://github.com/Idineshs/multilingual-ai-claims-platform/pull/3). The feature/local-ai branch started from fc3a0ed.

| Commit | Evidence |
|---|---|
| 4c16cf7 | Compared two local Qwen models and two Groq-hosted GPT-OSS models on a fictional motor incident. |
| 12c4cbf | Separated structured extraction from safety routing. Verified the English example offline and live. |
| e412bc9 | Added three offline checks and an opt-in English and Spanish comparison. Pushed to feature/local-ai. |

**Mac regression run** — Seven offline tests passed in 1.965 seconds. The original four V1 checks passed alongside three checks for equivalent routing, missing vehicle condition and pausing intake when unsafe.

**Live text evaluation** — The English and Spanish versions of one incident matched 14/14 expected field values. See [model evaluation](MODEL_EVALUATION.md) for the evidence and limitations.

**Interview demonstration** — Show how the initial models requested administrative details before checking safety. Explain how Pydantic checks the structure of extracted facts and Python selects a safety question. Incorrect facts can still lead to an incorrect decision.

**CV evidence** — Benchmarked four local and hosted model configurations and tested structured claims extraction on paired English and Spanish reports using Python and Pydantic.

## Phase 2 · Database foundation

Phase 1 merged in [PR #4](https://github.com/Idineshs/multilingual-ai-claims-platform/pull/4). Database implementation commit `f338838` introduced four [history tables](DATABASE.md), a verified TLS connection and migration `bd5dd3ad78e9`.

| Evidence | Result |
|---|---|
| Neon PostgreSQL 18.7 | Retrieved CLM-DEMO-001 after reconnecting. Joined one claim to two calls, two sessions and four messages with Spanish originals and English translations. |
| Manual integrity checks on Neon | Duplicate turn skipped, orphan call rejected and temporary claim absent after transaction rollback. |
| Alembic | Current revision matched head. No new upgrade operations detected. |
| Mac offline regression suite | 14 tests passed in 2.206 seconds, including seven temporary SQLite checks. |

**Interview example** — Explain how a session number distinguishes reconnections within a call and how a unique turn number per session prevents duplicate messages. The reconnect case ran offline. Neon held one session per call.

## Phase 3 · Backend API and mock insurer

The Mac run through commit `052bda1` passed **58 tests in 2.103 seconds**. This local suite and the following manual Swagger checks provide separate evidence. See the [API walkthrough](API.md).

| Manual check | Observed result |
|---|---|
| Draft creation and lookup | CLM-DEMO-002 retained its ID, timestamp and draft status. Duplicate, blank and unknown references returned 409, 422 and 404 respectively. |
| Calls and retries | A repeated request returned the original call and session. A fresh request created a second call. |
| Reconnection | Session 2 retained its ID on retry. Skipping to 4 was rejected. |
| Messages | Two manually supplied Spanish turns and English translations were saved. A repeated turn was rejected. |
| History | Two calls, three sessions and two ordered messages. Both calls had no end time. Two sessions had no messages. |
| Simulator | POL-DEMO-001 was found. A retry returned the same simulated receipt. A false review flag was rejected. |

The offline tests also checked isolation between claims, rollback, storage failures and preservation of draft status after simulation. The simulator only checks a supplied flag. No reviewer identity was verified.

## Phase 4 · Speech input

- The Mac suite passed 71 tests in 2.427 seconds, including five benchmark and eight speech API tests. Automated speech API tests used a mocked provider.
- Live checks covered denied cloud permission and five successful uploads. The [results](SPEECH_BENCHMARK.md) include two Spanish voices, English with and without noise, and a Hindi injury error.
- Git tracked no files under test_audio. All seven WAV and six AIFF files were ignored. A separate temporary copy disappeared when the Python context exited. The source recording remained available.

## Next checkpoint

Check CI and review the branch. Local whisper.cpp Base comparison remains pending. Live concurrency, authenticated access and call closure remain open.

**V1 demonstration** — load the Spanish fixture, explain why a missing driveability answer produces REVIEW, then show the nine-case priority test. The example demonstrates deterministic triage and preservation of uncertainty. It cannot demonstrate live translation quality.

© Dinesan Salimkumar. All rights reserved for original contributions.
