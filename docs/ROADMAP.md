# V2 development roadmap

[Overview](../README.md) · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)

## Gantt chart by phase

Each column represents one phase. A solid block marks planned work. The top rows group related activities and the lower rows identify each phase’s main deliverable. Width indicates sequence, not elapsed time or percentage complete.

```text
Work included                        0  1  2  3  4  5  6  7  8  9 10 11 12 13 14
Documentation and test evidence      █  █  █  █  █  █  █  █  █  █  █  █  █  █  █
Model and speech evaluation          ·  █  █  █  █  █  █  █  ·  ·  ·  ·  ·  ·  ·
Storage and API integration          ·  ·  █  █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
Voice and conversation               ·  ·  ·  ·  █  █  █  █  ·  ·  ·  ·  ·  ·  ·
Knowledge and concurrency            ·  ·  ·  ·  ·  ·  ·  ·  █  █  ·  ·  ·  ·  ·
Review and reporting                 ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  █  ·  ·  ·
Assurance and release                ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  █  █
────────────────────────────────────────────────────────────────────────────────
P00  Audit, Mac checks and V1 tag    █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
P01  Local model comparison          ·  █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
P02  Claim history and migrations    ·  ·  █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
P03  API and insurer simulator       ·  ·  ·  █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
P04  Recording and transcription     ·  ·  ·  ·  █  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·
P05  Spoken replies and interruption  ·  ·  ·  ·  ·  █  ·  ·  ·  ·  ·  ·  ·  ·  ·
P06  English and Spanish evaluation  ·  ·  ·  ·  ·  ·  █  ·  ·  ·  ·  ·  ·  ·  ·
P07  Safety and follow-up questions  ·  ·  ·  ·  ·  ·  ·  █  ·  ·  ·  ·  ·  ·  ·
P08  Policy retrieval and citations  ·  ·  ·  ·  ·  ·  ·  ·  █  ·  ·  ·  ·  ·  ·
P09  Concurrent calls and retries    ·  ·  ·  ·  ·  ·  ·  ·  ·  █  ·  ·  ·  ·  ·
P10  Handler review and handover     ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  ·  ·  ·  ·
P11  Analytics and quality reports   ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  ·  ·  ·
P12  Security and recovery tests     ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  ·  ·
P13  Public demo and private UI      ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █  ·
P14  Release and integration guide   ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  █
```

## What each phase must demonstrate

Phase 3 now includes a local API and insurer simulator. [Validation evidence](PROGRESS.md) covers the fictional workflow. Concurrent PostgreSQL retries and access controls remain open. Phase 4 has a working cloud transcription route and [synthetic speech results](SPEECH_BENCHMARK.md). The planned local whisper.cpp Base comparison remains open.

| Phase | Deliverables and acceptance checks |
|---|---|
| 0 Baseline | Compare both Mac folders, verify Git, Python, Homebrew and Ollama, rerun four tests locally, tag verified V1 and record the commit. |
| 1 Local AI | Check licences and sizes. Compare Qwen3 1.7B and Qwen2.5 7B sequentially on identical fictional English and Spanish text. Record model and prompt versions, field errors, invented facts, safety misses, latency, CPU, memory pressure and swap. Separate development and evaluation cases. |
| 2 Storage | Review an ER diagram before SQL. Use PostgreSQL, SQLAlchemy and Alembic. Test migrations, two calls on one claim, unique sessions, duplicate rejection and correction history with evidence. |
| 3 API | Define the integration contract and build a mock insurer for fictional policy lookup and claim submission. Test FastAPI contracts for valid, invalid and repeated requests and two isolated synthetic sessions. |
| 4 Speech input | Benchmark multilingual whisper.cpp Base on consented synthetic clips. Report word and character errors and exact critical fields by language, accent and noise. Test private file deletion. |
| 5 Spoken replies | Test macOS speech locally, interruption and resumption. Measure turn latency. |
| 6 Languages | Verify paired original and English segments with speaker and time. Score detection, translation and pronunciation separately for English and Spanish. Gate later languages independently. |
| 7 Conversation | Test immediate danger, unknowns, conflicts, one question per turn, confirmation and handover. Require all scripted urgent cases to escalate. |
| 8 Knowledge | Start with owned fictional policies and PostgreSQL text search. Measure citation accuracy and unsupported answer refusals. Compare pgvector only if needed. |
| 9 Concurrency | Interleave two callers over WebSockets. Test cancellation, independent disconnect, reconnect, retries and bounded queues. Require zero cross-session leakage. Report actual response delays. |
| 10 Review | Test approved handover, missing policies and safe retry after a lost receipt. Verify role restrictions, evidence links and traceable corrections without overwriting customer statements. |
| 11 Analytics | Reconcile completion, missing fields, duration, corrections, escalation and accuracy by language against known fixture totals. |
| 12 Assurance | Retest permissions, consent, redaction, retention, deletion, injection resistance, backup restoration and failures. Document UK GDPR review needs. |
| 13 Website | Test a synthetic public demo and separately protected reviewer interface. Publish measured results and author links. |
| 14 Release | Reproduce setup from clean checkout, publish API examples, verify mock integration and CI and diagrams, tag release and estimate hosting and telephone costs separately. |

## How we will measure results

- **Speech and language** — compare against reviewed reference transcripts. Report word and character error rates and exact matches for registration, names, dates, times, locations and numbers. Break down results by language, accent and noise. Review injury mistranslations individually.
- **Claims handling** — measure correct fields, invented details, missing answers, unnecessary questions, escalation misses and unsupported policy answers. Record the numerator and denominator for each result.
- **Operations** — track completion, conversation duration, corrections, escalation, latency, CPU, memory, queue delay and failed jobs. Separate model processing time from total caller wait.
- **Evidence** — record dataset, model and prompt versions, hardware, sample size and known limitations. Keep development examples separate from held-out evaluation cases.

## Development approach

Use small feature branches and pull requests into main. Add automated tests, update diagrams and record evidence with each change. Use a separate develop branch only if parallel releases need it. Preserve the tested V1 commit before changing the working application.

Start with native tools and a zero-additional-spend goal. Verify pricing, quotas, licences and permitted reuse before adopting a service, model, voice or document. Defer containers, dedicated search and monitoring infrastructure until measurements justify them.

## Longer-term dataset and research

Start with a few fictional cases. The eventual collection targets are 500 questions and answers, 250 incidents, 500 simulated conversations, 300 terminology entries, 100 challenging scenarios, 100 multilingual evaluation conversations and at least 50 consented voice samples. These are targets only.

Consider fine-tuning only after measuring gaps in prompts, rules and retrieval. Never train automatically on customer conversations. Larger load tests and telephone gateways require separate capacity and cost assessments. Real insurer connections are outside this release.

---

© Dinesan Salimkumar. All rights reserved for original contributions.
