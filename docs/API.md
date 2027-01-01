# Phase 3 · Backend API and insurer simulator

[Overview](../README.md) · [Roadmap](ROADMAP.md) · [Database](DATABASE.md)

**Proposed contract.** Phase 2 provides the database. These FastAPI routes still need implementation and tests. Use fictional reports only.

## What the demo will show

A caller reports an accident in Spanish. A handler reads the original message and English translation. When the caller reconnects, the next session belongs to the same call. A later call about a witness appears under the same claim. The handler can try a fictional policy lookup and simulate submitting the draft.

```mermaid
flowchart LR
    Client[Local API client] --> API[FastAPI]
    API --> DB[(Claims, calls, sessions and messages)]
    API --> Mock[Mock insurer]
    Mock --> Fixtures[Fictional policies and simulated receipts]
```

Start with FastAPI's interactive documentation at `/docs` on localhost. Streamlit integration can follow once the contract passes tests. The first endpoint, `GET /health`, returns HTTP 200 and `{"status":"ok"}` without contacting Neon or an AI provider. It checks the API process only.

## Draft and conversation endpoints

All paths below use the prefix `/api/v1`. Requests and responses use JSON. The server generates record IDs and timestamps. The client generates a UUID request_id once per new call and reuses it on retries.

| Method and path | Input | Success |
|---|---|---|
| POST /claims | claim_ref | 201 with claim_id, claim_ref, status draft and created_at |
| GET /claims/{claim_ref} | Claim reference | 200 with the same four fields |
| POST /claims/{claim_ref}/calls | request_id | 201 with call_id, session_id and session_no 1 |
| POST /calls/{call_id}/sessions | Next session_no | 201 with session_id and session_no |
| POST /sessions/{session_id}/messages | turn_no, speaker, language_code, original_text and optional english_translation | 201 with message_id and turn_no |
| GET /claims/{claim_ref}/history | Claim reference | 200 with nested calls, sessions and messages, including both text fields |

Create a call and its first session in one transaction. If either insert fails, roll back both. A repeated request_id for the same claim returns 200 with the original call and first session, even after reconnection. Reuse for another claim returns 409. Enforce uniqueness in the database so simultaneous retries cannot create extra calls.

Order calls by started_at then call_id, sessions by session_no and messages by turn_no. Keep empty sessions visible. A known claim with no calls returns an empty calls list.

### Example requests

Create a fresh draft with `POST /api/v1/claims`.

```json
{"claim_ref":"CLM-DEMO-002"}
```

Start the call with `POST /api/v1/claims/CLM-DEMO-002/calls`.

```json
{"request_id":"213dd4e5-cbb1-4201-b3df-3a9c84ee8fc6"}
```

Use the returned session_id in `POST /api/v1/sessions/{session_id}/messages`.

```json
{
  "turn_no": 1,
  "speaker": "caller",
  "language_code": "es",
  "original_text": "He encontrado un testigo.",
  "english_translation": "I have found a witness."
}
```

## Mock insurer contract

Keep the simulator separate from the four database tables. Use an in-memory fixture for policy POL-DEMO-001 and a temporary receipt store. No request reaches an insurer.

| Method and full path | Behaviour |
|---|---|
| GET /mock/v1/policies/{policy_ref} | Return 200 with policy_ref and simulated=true for the fixture or 404 for an unknown reference. This lookup makes no coverage decision. |
| POST /mock/v1/submissions | Require claim_ref, policy_ref, request_id and a handler's explicit review_confirmed=true. Check both references. Return 201 with receipt_id and simulated=true. |

Return 200 and the same receipt for an identical retry. Return 409 if the same request_id carries different data. Receipt history resets when the simulator restarts. A receipt leaves the local claim status unchanged. The review flag demonstrates a manual step and cannot authenticate a handler.

## Validation and boundaries

- Use Pydantic to reject extra fields, blank required strings, malformed UUIDs, nonpositive sequence numbers and speakers outside caller, assistant and handler.
- Return 422 for invalid input or missing review confirmation, 404 for missing records, 409 for duplicate claim references, session numbers or turns, and 503 for unavailable storage. Return safe error codes without raw input, database details or credentials.
- Bind to 127.0.0.1. Add authentication and record-level permissions before shared access. Knowing a claim reference does not establish access rights.
- Keep AI evaluation separate and opt-in. Never forward stored messages automatically to a cloud model. Humans retain responsibility for liability, coverage, fraud review and settlement.

## Acceptance tests

1. Check health with database and AI credentials absent.
2. Create a draft, start a call, reconnect, save bilingual turns and verify ordered history across two calls.
3. Interleave two fictional claims with separate sessions. Verify each history contains only its own messages.
4. Test invalid input, unknown parents, duplicate turns, repeated call requests and conflicting retries. Force first-session creation to fail and verify rollback.
5. Check known and unknown policies, missing review confirmation, successful mock submission and receipt replay. Confirm no external insurer traffic.
6. Run automated tests against isolated test storage. Verify concurrent retries separately on disposable PostgreSQL before claiming concurrency support.

© Dinesan Salimkumar. All rights reserved for original contributions.
