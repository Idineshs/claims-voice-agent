# How a motor claim moves through the platform

[Overview](../README.md) · [Roadmap](ROADMAP.md) · [Validation](PROGRESS.md)

![V1 single recording and V2 conversation compared side by side](claims-architecture.svg)

## V1 · Current implementation

```mermaid
flowchart TD
    UI[Streamlit in app.py] --> E[Load fictional Spanish report]
    UI --> W[Record WAV and explicitly submit]
    W --> L{Valid clip size?}
    L -->|No| X[Show error and add no draft]
    L -->|Yes| T[Gemini transcription and translation]
    T --> P[Pydantic Transcript]
    P --> F[Gemini extraction from both texts]
    F --> D[Pydantic Details]
    E --> R[Python priority rules in intake.py]
    D --> R
    R --> Q[Latest 20 drafts in this session]
    Q --> H[Handler checks evidence and missing answers]
```

The offline path builds validated objects from fixed values. The voice path rejects empty or oversized clips. Provider or validation failures also leave the queue unchanged. A valid field can still be factually wrong. A handler must compare the draft with the caller's account.

## Phase 3 API

The solid arrows below show the current local demo. The [endpoint guide](API.md) includes the request bodies. The V1 Streamlit app and text extraction experiments run independently.

```mermaid
flowchart TD
    Browser[Swagger UI in the browser] -->|HTTP on localhost| Server[Uvicorn]
    Server --> API[FastAPI and Pydantic validation]
    API -->|/api/v1| Claims[Claims and conversation routes]
    Claims --> SQL[SQLAlchemy and psycopg]
    SQL -->|Verified TLS| Neon[(Neon PostgreSQL)]
    API -->|/mock/v1| Mock[Insurer simulator]
    Mock --> Policy[Fictional policy fixture]
    Mock -->|Read claim for submission| Claims
    Mock --> Memory[Temporary receipts in process memory]
```

### How a handler retrieves a conversation

A fictional caller reports a collision near Manchester Airport in Spanish. The connection drops. The caller reconnects and the handler wants to read the exchange.

```mermaid
sequenceDiagram
    participant H as Handler using Swagger UI
    participant A as Uvicorn and FastAPI
    participant D as PostgreSQL
    participant M as Local simulator
    H->>A: GET /api/v1/claims/CLM-DEMO-002/history
    A->>D: Select the claim and join calls, sessions and messages
    D-->>A: Ordered rows including empty sessions
    A-->>H: 200 JSON with original text and supplied translations
    H->>A: GET /mock/v1/policies/POL-DEMO-001
    A->>M: Check fictional reference
    M-->>H: Simulated policy via API
    H->>A: POST /mock/v1/submissions with review confirmed
    A->>M: Validate submission and check request ID
    M->>D: Read claim through the claims module on first submission
    D-->>M: Existing draft
    M-->>H: Temporary receipt via API
```

Swagger UI reads the OpenAPI description and acts as a client. Uvicorn receives the HTTP request. FastAPI matches the method and path, validates inputs and calls Python. SQLAlchemy builds a parameterised query and psycopg communicates with Neon. The backend groups rows into calls, sessions and turns. The browser receives JSON and never needs the database password.

An insurer could build a client against the same documented HTTP contract. A real deployment would need authentication, permissions per claim, audit records, privacy controls and an approved integration. Here the simulator runs inside the same server. No external insurer receives data. The policy lookup cannot establish ownership or coverage.

## Phase 4 speech input

```mermaid
flowchart TD
    A[Swagger UI or curl] -->|Synthetic WAV| B[Local FastAPI upload]
    B --> C{Cloud permission?}
    C -->|No| D[Reject locally]
    C -->|Yes| E{Valid short PCM WAV?}
    E -->|No| D
    E -->|Yes| F[Rebuild audio in memory and close upload]
    F -->|clip.wav| G[Groq Whisper Large V3 Turbo]
    G --> H[Transcript and language]
    H --> I[JSON response for human review]
```

The speech endpoint needs no database connection. It strips the original filename and extra WAV metadata before sending audio. The audio itself can still identify a speaker. A future integration must define who verifies a transcript before saving it. See [speech limits](API.md#speech-input).

## V2 · Proposed application



Start with one Python application. The boxes describe responsibilities that can be tested separately. Keep Streamlit during development and introduce the public web interface after backend validation.

```mermaid
flowchart TD
    B[Browser microphone] <--> G[FastAPI and WebSockets]
    TEL[Future telephone gateway] -.-> G
    G <--> S[Isolated call session]
    S --> STT[Speech recognition with whisper.cpp]
    STT --> T[Keep original text and English translation]
    T --> A{Immediate danger or urgent concern?}
    A -->|Yes| U[Safety guidance and urgent human handover]
    A -->|No or unclear| O[Conversation engine]
    O <--> R[Python rules and Pydantic validation]
    O <--> P[Configurable AI provider]
    P <--> L[Local Ollama]
    P <-.-> C[Optional Gemini]
    O <--> K[Approved knowledge and source references]
    O -->|Next question or confirmation| V[Text to speech]
    V --> S
    O -->|Draft and evidence| DB[(PostgreSQL)]
    S -->|With consent| FS[Private audio files]
    FS -->|References only| DB
    U --> H[Authorised handler]
    DB <--> H
    DB --> M[Aggregated quality and operations metrics]
    H -->|Approved handover| I[Integration API]
```

### Conversation rules

1. Check immediate safety first. If unclear, ask a safety question before routine details. Urgent cases bypass normal completion. Provide a human route when speech or AI fails.
2. Ask one question at a time. Keep unknown answers, skip settled facts and clarify conflicting statements. Confirm critical details before summarising.
3. Collect relevant policy, contact, vehicle, incident, damage, passenger, injury, recovery, third-party, police, witness and evidence information. Record follow-up actions and the preferred contact method.
4. Preserve the original statement and its translation. Link each extracted field to evidence. Keep reviewer corrections separate from caller statements.

For example, “He tenido un accidente y mi coche no funciona” means the caller reports an accident and a car that is not working. Ask “¿Está en un lugar seguro?” first. Confirm driveability and injuries separately. Never infer that nobody was hurt.

### Technical choices

| Component | Proposed approach and reason |
|---|---|
| AI | Select a provider through configuration. Benchmark Qwen3 1.7B against Qwen2.5 7B one at a time on the 8 GB Mac. Keep speech recognition separate. Never send data to a cloud fallback automatically. |
| Speech | Evaluate multilingual Whisper Base with whisper.cpp and macOS speech output. Test English and Spanish separately. Evaluate Malayalam, Hindi, Arabic and mid-call switching later. |
| Knowledge | Retrieval-augmented generation (RAG) finds relevant approved passages before answering. Start with versioned fictional policies and PostgreSQL full-text search. Compare pgvector semantic search only if useful. Cite sources or refer to a handler. |
| Persistence | Use SQLAlchemy for database access and Alembic for schema changes. Use relational keys and constraints for identity and JSONB for flexible metadata. Keep recordings private and searchable through authorised transcript and metadata queries. |
| Capacity | Begin with application-managed sessions and a bounded queue. Add shared state such as Valkey only if multiple processes need it. Two connected callers can still wait for one model. |
| Privacy | Use synthetic data, minimise collection, record consent, restrict roles, encrypt sensitive data, mask logs and test deletion. Treat transcripts and retrieved text as untrusted. Review UK GDPR obligations before real-world use. |

## V2 · One claim, several calls

This conceptual relationship diagram guides Phase 2. Review identifiers, constraints, indexes and deletion rules before writing migrations. Add tables only as features need them.

```mermaid
erDiagram
    CUSTOMER ||--o{ PARTICIPATION : has
    CLAIM ||--o{ PARTICIPATION : involves
    CLAIM o|--o{ CALL : groups
    CALL ||--|{ SESSION : uses
    CALL ||--o{ SEGMENT : contains
    SEGMENT ||--o{ TRANSLATION : has
    CALL ||--o{ RECORDING : references
    CLAIM ||--o{ FIELD : records
    FIELD ||--o{ EVIDENCE : cites
    SEGMENT ||--o{ EVIDENCE : supports
    FIELD ||--o{ REVIEW : receives
    CLAIM ||--o{ ACTION : requires
```

A claim identifies the case, a call identifies one interaction and a session identifies a connection. A new call may start before the claim is known. Verify identity and access before linking a returning caller. Preserve timestamps, speakers, language, model and prompt versions. Never share caller context based on a claim reference alone.

## V2 · Where the product ends

An application programming interface (API) defines how two systems exchange requests and results. The internal API serves the web app. The integration API exchanges selected information with an insurer.

```mermaid
flowchart TB
    C[Customer] <--> A
    subgraph Product[Planned claims platform]
        A[Voice and web intake] <--> B[Claims service]
        B <--> D[(Claims and evidence)]
        B <--> H[Private handler workspace]
        D --> Q[Operational analytics]
        B <--> I[Integration API]
    end
    I <-->|Synthetic contract tests| M[Mock insurer with fictional policies and claims]
    I -.->|Future only| P[Insurer policy administration]
    I -.->|Future only| F[Insurer claims management]
    F -.-> W[Insurer data warehouse or Fabric]
    W -.-> BI[Power BI]
```

The mock insurer is part of the demonstration. Dotted links show possible external integrations. The insurer would retain its official records. Any live connection would require separate authorisation, security review and operational testing.

### Proposed handover and retry behaviour

```mermaid
sequenceDiagram
    participant H as Handler
    participant A as Integration API
    participant M as Mock insurer
    H->>A: Request fictional policy lookup
    A->>M: Fetch permitted policy details
    M-->>A: Return policy or no match
    A-->>H: Display result for verification
    H->>A: Approve verified draft
    A->>M: Submit with unique request key
    alt Receipt returned
        M-->>A: External reference
        A-->>H: Show confirmed receipt
    else Timeout
        A-->>H: Mark pending confirmation
        A->>M: Retry with the same key
        M-->>A: Return one reference for this submission
        A-->>H: Reconcile status
    end
```

An unmatched policy goes to manual review. A repeated request must never create a second case. The receipt confirms delivery only. It cannot establish coverage or liability.

---

© Dinesan Salimkumar. All rights reserved for original contributions.
