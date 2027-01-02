# Multilingual motor claims voice agent

**Dinesan Salimkumar** · [GitHub](https://github.com/Idineshs) · [LinkedIn](https://www.linkedin.com/in/idineshs/)

[Architecture diagrams](docs/ARCHITECTURE.md) · [Phase chart and roadmap](docs/ROADMAP.md) · [Progress and test evidence](docs/PROGRESS.md)

**V2 Phase 4 · Speech input, claims API and mock insurer.** Use fictional reports only. A claims handler must verify every draft.

[Run the API demo](docs/API.md) · [Follow a request through the system](docs/ARCHITECTURE.md#phase-3-api)

The FastAPI backend stores draft claims, calls, reconnections and multilingual messages in PostgreSQL. One history request returns the whole conversation. The mock insurer issues temporary receipts. The Streamlit prototype and text extraction experiments run separately.

[Speech input](docs/API.md#speech-input) accepts a short synthetic WAV and sends it to Groq Whisper only with explicit permission. The transcript stays separate from claim records. In our [speech trials](docs/SPEECH_BENCHMARK.md), added noise changed “hit” to “hid”. Confirm the incident and injury details before using a transcript.

First Notification of Loss (FNOL) is the first report of an incident to an insurer. A caller might say nobody was hurt but leave out whether the car can be driven. This app keeps that answer unknown and prompts a handler to follow up.

![Spanish example with REVIEW priority and a missing driveability answer](demo.png)

## What works today

- The offline example uses a predefined Spanish report, English translation and fields. It requires no API key.
- The optional voice workflow sends a recorded clip to Gemini for transcription and translation. A second request extracts the policyholder name, registration, location, English summary, injury status and whether the vehicle is undrivable.
- Pydantic checks the response structure. Python assigns a suggested priority. The Streamlit session holds the latest 20 drafts in memory.

| Reported facts | Suggested priority |
|---|---|
| Injury or inability to drive the vehicle reported | HIGH |
| Neither affirmative and at least one answer unknown | REVIEW |
| Both explicitly denied | STANDARD |

The app cannot file a claim, dispatch help or speak back to a caller. Translation accuracy and simultaneous live calls remain unverified.

## V2 development

The [model evaluation](docs/MODEL_EVALUATION.md) compares local and hosted AI. In a paired English and Spanish text test, both reports matched the seven expected fields. Python applies the safety rules.

The [database guide](docs/DATABASE.md) covers Neon PostgreSQL, SQLAlchemy and Alembic. A manual database test retrieved four bilingual messages across two calls for one fictional claim. The Streamlit demo still uses session memory. Run the offline tests without Neon credentials.

## Run V1 locally

From the repository root on macOS or Linux, use Python 3.11 or 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py
```

Select **Load fictional report**. Check for **REVIEW** and a prompt about driving the vehicle. Clear the session to remove the drafts from the queue.

### Optional voice demo

Create a local file named `.env` beside `app.py`. Replace both placeholders with credentials and a model available to your account that supports audio and structured JSON.

```dotenv
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=your_model_here
```

Keep this file out of Git. Check current provider terms, pricing, quotas and retention before submitting. Restart Streamlit, choose **Voice with Gemini** and grant microphone access on localhost or HTTPS. Record a fictional clip up to 5,000,000 bytes. Submission sends audio and text to Google and may incur charges. Clearing the app session cannot delete provider copies.

Try “My parked car was hit. Nobody was injured. The car cannot be driven.” Check the transcript, translation and expected HIGH priority against the recording.

## Where V2 fits

The goal is a standalone intake and follow-up platform. A customer could report an accident by voice, answer one question at a time and return later about the same claim. A handler could inspect evidence, correct the draft and approve a handover.

```mermaid
flowchart LR
    C[Customer] <--> A[Voice intake]
    A --> H[Handler review]
    H --> I[Integration API]
    I <--> M[Fictional insurer]
    H --> Q[Quality reporting]
```

The planned demonstration ends at a documented API tested with a fictional insurer. Connecting live insurer systems, selling policies and providing quotes are outside scope. Authorised humans retain decisions about liability, coverage, fraud allegations and settlement.

## Authorship

© Dinesan Salimkumar. All rights reserved for original contributions. Third-party components retain their respective terms. Development included assistance from Claude, Gemini and ChatGPT.
