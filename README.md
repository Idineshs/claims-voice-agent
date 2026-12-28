# Multilingual motor claims intake

**Dinesan Salimkumar** · [GitHub](https://github.com/Idineshs) · [LinkedIn](https://www.linkedin.com/in/idineshs/)

A caller says nobody was injured but never says whether the car can be driven. The correct next step is a follow-up question. This first notice of loss (FNOL) prototype preserves that uncertainty in an English draft for a claims handler.

![Fictional Spanish report with an unanswered vehicle condition question](demo.png)

## Try the example

From the project root with Python 3.11 or 3.12 on macOS or Linux, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py
```

Select **Load fictional report**. The Spanish example should display **REVIEW** and a question about drivability. The translation and extracted fields in this example are predefined. Clear the session to remove the drafts from the app queue.

## Voice workflow

```mermaid
flowchart LR
 A[Microphone] --> B[Explicit submission]
 B --> C[Gemini transcription and translation]
 C --> D[Gemini field extraction]
 D --> E[Pydantic validation]
 E --> F[Python priority rules]
 G[Offline fixture] --> F
 F --> H[Handler review]
```

1. Copy `.env.example` to `.env`. Set `GEMINI_API_KEY` and `GEMINI_MODEL` to a key and a model available to your account supporting audio input and structured JSON. Keep the key local.
2. Restart Streamlit. Choose **Voice with Gemini** and grant microphone access on localhost or HTTPS.
3. Record a fictional report under 5 MB. Try “My parked car was hit. Nobody was injured. The car cannot be driven.” Select **Submit to Gemini**. Confirm the original transcript, translation and suggested HIGH priority against the recording.

Submission sends audio and text to Google and can incur charges. Never record actual claimants, identifiers or medical information. The app retains up to 20 drafts in session state and has no database. Clearing the session does not control provider retention.

## What the handler sees

| Evidence | Suggested priority |
|---|---|
| Injury or undrivable vehicle explicitly reported | HIGH |
| At least one answer missing or unclear, neither affirmative | REVIEW |
| Both explicitly denied | STANDARD |

[The intake module](intake.py) validates both responses and assigns priority in Python. [Tests](test_intake.py) cover all nine combinations, malformed fields, a simulated two-call Gemini response and queue clearing. Schema checks cannot establish translation accuracy. A human must verify every draft. The demo does not dispatch assistance, adjudicate coverage or file claims.

## Authorship

© 2026 Dinesan Salimkumar. Please credit the original author and do not republish this project as your own. Development included assistance from Claude, Gemini and ChatGPT. Third-party components retain their respective terms.
