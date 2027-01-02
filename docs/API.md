# Backend API, speech input and insurer simulator

[Overview](../README.md) · [Roadmap](ROADMAP.md) · [Database](DATABASE.md)

**Local demonstration · Fictional data only.** Keep the server on localhost. Anyone who can reach it can access the demo records. See [how the connection works](ARCHITECTURE.md#phase-3-api).

## Run the demo

With the virtual environment active and dependencies installed, run from the repository root.

```bash
python -m unittest -v
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Expand a route, choose **Try it out**, enter the values and select **Execute**. Read **Server response** for the actual result. **Example Value** shows generated documentation.

`GET /health` returns `{"status":"ok"}` without checking storage. The policy fixture also works offline from Neon. For claims and new submissions, configure DATABASE_URL in the ignored .env file and apply the [database migration](DATABASE.md) to a demo database. Keep credentials out of screenshots and Git. Health, claims and simulator routes work without an AI key.

## Speech input

`POST /api/v1/transcriptions` accepts multipart form data. Use fictional audio only. Set `GROQ_API_KEY` in the ignored .env file for live transcription. Each accepted upload uses Groq quota. The server makes one request with no automatic retries.

In Swagger UI, expand **Speech**, select **Try it out**, choose a file and set **allow_cloud** to true. Alternatively, run this command from the project root with the server running and your own synthetic clip available.

```bash
curl -sS http://127.0.0.1:8000/api/v1/transcriptions \
  -F 'file=@test_audio/EN-01.wav;type=audio/wav' \
  -F 'allow_cloud=true'
```

Use mono 16 kHz 16-bit PCM WAV, up to 30 seconds and 1,000,000 file bytes. The form defaults to false. Even with false, the browser sends the file to the local backend, which rejects it before contacting Groq.

| HTTP | Meaning |
|---|---|
| 200 | JSON with text, language, model, audio_seconds, processing_seconds and human_review_required set to true |
| 411 / 413 | Missing or unsupported length, or size or duration limit exceeded |
| 415 / 422 | Invalid format, empty or incomplete audio, missing file or missing consent |
| 429 | Provider rate or quota limit |
| 502 / 503 / 504 | Provider failure or incomplete result, missing configuration or timeout |

Processing time measures the server-side provider step. The review flag signals that a person should verify the result. It does not record approval. No transcript is automatically added to a conversation.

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

### Continue the Manchester example

1. For a fresh run use an unused claim reference. If CLM-DEMO-002 already exists, read its history first. Generate a fresh request ID with `python -c "import uuid; print(uuid.uuid4())"` for each new call.
2. Reconnect using `POST /api/v1/calls/{call_id}/sessions` with `{"session_no":2}`. A new session closes the previous open one at the reconnect time. Retrying 2 returns the same ID with 200. Skipping a number or extending an ended call returns 409.
3. Post messages to the open session. Supply the original text and any translation yourself. A closed session or duplicate turn returns 409. Use positive turn numbers in conversation order. The endpoint allows gaps.
4. Retrieve [the example history](http://127.0.0.1:8000/api/v1/claims/CLM-DEMO-002/history). In the recorded run, call one contained an empty session followed by two bilingual turns in session two. Call two contained one empty session.

## Mock insurer contract

The fixture and receipts live in the local Python process. A submission reads the claim from PostgreSQL. No insurer or AI service receives a request.

| Method and full path | Behaviour |
|---|---|
| GET /mock/v1/policies/{policy_ref} | Return 200 with policy_ref and simulated=true for the fixture or 404 for an unknown reference. This lookup makes no coverage decision. |
| POST /mock/v1/submissions | Require claim_ref, policy_ref, request_id and a handler's explicit review_confirmed=true. Check both references. Return 201 with receipt_id and simulated=true. |

Return 200 and the same receipt for an identical retry. Return 409 if the same request_id carries different data. Receipt history resets when the simulator restarts. A receipt leaves the local claim status unchanged. The review flag demonstrates a manual step and cannot authenticate a handler.

### Try a simulated submission

After reviewing the fictional draft, use the following body in Swagger UI. The client supplies the review flag. It cannot prove that a handler reviewed the claim.

```json
{
  "claim_ref": "CLM-DEMO-002",
  "policy_ref": "POL-DEMO-001",
  "request_id": "713ba275-84d9-4db2-89f7-4900df847ac1",
  "review_confirmed": true
}
```

Expect 201 with a simulated receipt. Repeat unchanged for 200 with the same receipt. Change the claim reference with the same ID for 409. A missing or false confirmation returns 422. A restart or code reload clears receipts. Use one server process for this demonstration.

## Validation and limits

- Missing records return 404, invalid input returns 422 and unavailable claim storage returns 503. A duplicate draft or message returns 409. Call and submission retries have their own replay rules above.
- Use [the test evidence](PROGRESS.md) to distinguish local checks from manual Neon results. SQLite cannot establish PostgreSQL concurrency behaviour.
- The messages endpoint stores supplied text. Translation, telephone calls, call closure and assistance dispatch remain outside this API. Authorised humans retain liability, coverage, fraud and settlement decisions.

© Dinesan Salimkumar. All rights reserved for original contributions.
