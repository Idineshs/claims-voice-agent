# Phase 2 · Motor claims database

**Neon PostgreSQL · Synthetic data only**

Migration `bd5dd3ad78e9` implements claims, calls, call_sessions and messages. Customers, participants, assessments and reviews remain design proposals. The example below illustrates the intended workflow.

## Setup and verification

Install the repository requirements in your virtual environment. For live checks use a disposable development database. Put its direct PostgreSQL URL in the ignored root .env file as DATABASE_URL. Keep credentials out of Git and screenshots. The connection module requires channel binding and verifies the server certificate and hostname using certifi. An environment variable takes precedence over the file.

Run `python database.py` for a read-only connection check. Review migration scripts before running `python -m alembic upgrade head` on a new development database. Check the revision with `python -m alembic current` and compare model metadata with `python -m alembic check`. A clean comparison covers changes Alembic can detect.

Run `python -m unittest -v test_database` for seven offline SQLite tests. They create temporary tables from models directly and do not execute PostgreSQL migrations.

## What was verified

The manual Neon run retrieved four predefined bilingual messages from two sessions across two calls for CLM-DEMO-001. Replaying an existing turn inserted no duplicate. PostgreSQL rejected an invalid claim reference on a call. A temporary claim disappeared after rollback. These checks used standalone Python commands. The Streamlit app still stores drafts in memory.

The three-session reconnect example below was exercised with synthetic records in SQLite. Migration downgrade and reapplication, concurrent retries, authorisation, interruption recovery and reviewer corrections remain unverified.

## One claim, two calls

Carlos reports an accident in Spanish. The application opens draft DEMO-001. His first call drops and he reconnects. The next day he calls again to add a witness. After verification, the handler links that new call to DEMO-001.

| Claim | Call | Session | What happened |
|---|---|---|---|
| DEMO-001 | A | A1 | Carlos reports the incident |
| DEMO-001 | A | A2 | Carlos reconnects after the interruption |
| DEMO-001 | B | B1 | Carlos adds witness information |

These labels illustrate **one claim, two calls and three sessions**. The database uses UUIDs internally. The public reference helps locate a case. It never grants access.

## Proposed entity relationship diagram

Each box represents a table. PK identifies a row, FK points to a related row and UK means unique. A circle allows zero, a vertical bar means one and a fork means many.

```mermaid
erDiagram
    customers ||--o{ claim_participants : joins
    claims ||--o{ claim_participants : includes
    claims o|--o{ calls : groups
    calls ||--|{ call_sessions : contains
    call_sessions ||--o{ messages : records
    messages ||--o{ assessments : supports
    assessments ||--o{ reviews : receives

    customers {
        uuid customer_id PK
        text display_name
    }
    claim_participants {
        uuid claim_id PK, FK
        uuid customer_id PK, FK
        text role PK
    }
    claims {
        uuid claim_id PK
        text claim_ref UK
        text status
        timestamptz created_at
    }
    calls {
        uuid call_id PK
        uuid claim_id FK
        uuid caller_id FK
        uuid request_id UK
        timestamptz started_at
        timestamptz ended_at
    }
    call_sessions {
        uuid session_id PK
        uuid call_id FK
        int session_no
        timestamptz connected_at
        timestamptz disconnected_at
    }
    messages {
        uuid message_id PK
        uuid session_id FK
        int turn_no
        text speaker
        text language_code
        text original_text
        text english_translation
        timestamptz recorded_at
    }
    assessments {
        uuid assessment_id PK
        uuid message_id FK
        jsonb extracted_fields
        text model_version
        text prompt_version
        text rules_version
        text priority
        text review_urgency
        timestamptz created_at
    }
    reviews {
        uuid review_id PK
        uuid assessment_id FK
        text reviewer_ref
        text decision
        jsonb reviewed_fields
        text reason
        timestamptz reviewed_at
    }
```

The optional caller link is shown separately to keep the main diagram readable.

```mermaid
erDiagram
    customers o|--o{ calls : makes
```

## Implementation sequence

1. **History (implemented tables)** — The first migration includes claims, calls, call_sessions and messages. A caller can start a call before a claim is identified. Create the first session with its call in one transaction. Introduce caller_id when customers are added.
2. **People** — Add customers and claim_participants for verified fictional identities. A customer can be a driver and a policyholder on the same claim. A caller can also be a witness. Never infer a role from “my car”. The nullable calls.caller_id references customers.customer_id.
3. **Evidence** — Add assessments and reviews. For the first prototype each assessment refers to one caller message. A later multi-message extractor will need individual evidence links. Defer policies, vehicles, audio files and vector search until their workflows need them.

## Data rules

- Require all fields except calls.claim_id, calls.caller_id, end times, translation and review reason. Require a reason for a correction. Store times with time zones and check end times do not precede starts.
- Generate a request_id before submitting a call. Reuse it for retries. The unique constraint must prevent concurrent duplicates. Return the existing call only for the same authorised request and matching input. Reject conflicting reuse. Roll back any draft created by a failed duplicate transaction.
- Require positive sequence numbers and unique pairs (call_id, session_no) and (session_id, turn_no). Sort by call start, call ID, session number and turn number. Index calls by (claim_id, started_at, call_id), participants by customer_id and child evidence rows by their foreign keys.
- Limit claim status to draft, in_review or closed. Restrict speaker to caller, assistant or handler. Require nonblank original text. Keep Spanish wording even after English translation becomes available.
- Validate the seven Phase 1 fields with Pydantic before saving JSONB. Preserve null names and yes/no/unknown safety answers. Restrict priority to HIGH, REVIEW or STANDARD and review urgency to urgent or routine. Record separate immutable assessments for later model runs.
- Store a reviewer’s confirmed or corrected snapshot in a new review row. Preserve every previous review, original statement and model output. Never treat a model prediction as a human decision.
- Keep real customer data out of development. Use a TLS connection, a restricted application role and a separate migration role. Keep DATABASE_URL in the ignored .env file. Never log credentials or transcripts. Scope history reads to authorised claims. Use disposable test data and a deliberate cleanup procedure.

## Acceptance checks before Phase 2 closes

- Apply Alembic migrations to an empty test database and test rollback and reapplication.
- Reload DEMO-001 after restarting Python. Verify two calls, three sessions and the correct message order.
- Replay a request concurrently. Verify one call, no orphan draft and no partial writes after a simulated failure.
- Verify that a different caller cannot retrieve DEMO-001 using the reference alone.
- Save a Spanish message and translation. Correct an extracted field twice and retrieve both reviews alongside the original evidence.
- Reject invalid foreign keys, duplicate turn numbers and invalid status values. Verify safe retry after a database connection interruption.

© Dinesan Salimkumar. All rights reserved for original contributions.
