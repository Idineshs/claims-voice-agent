# Phase 1 · Local and cloud model evaluation

**Decision so far** — Test GPT-OSS 20B next for interactive use and keep Qwen3 1.7B for offline experiments. Neither is ready to choose the next safety question unaided.

## EN-01 · Fictional motor claim

> Someone hit my car this morning near Manchester Airport. My wife is injured and my car cannot be driven.

The [shared prompt](../benchmark_local.py) requests important details, priority and one follow-up question without invented facts. The expected priority is HIGH under V1 rules. A suitable first question is “Are you and your wife safe where you are?” Leave the driver, policyholder, exact time, other vehicle and coverage unconfirmed.

## Measured results

One reported Python run per configuration. The repeated paste of the 20B output counts once. Both cloud results came from inline Python before [the reusable script](../benchmark_cloud.py) was created.

| Model | Elapsed | Load | Generation | Loaded size | System swap before → after |
|---|---:|---:|---:|---:|---:|
| Qwen3 1.7B, thinking off | 7.85 s | 2.08 s | 24.61 tokens/s | 1.44 GB | 1042.31 → 1042.31 M |
| Qwen2.5 7B | 22.66 s | 5.97 s | 5.18 tokens/s | 5.21 GB | 1793.38 → 2845.44 M |
| Groq GPT-OSS 20B | 0.41 s | — | — | Remote | Unmeasured |
| Groq GPT-OSS 120B | 0.54 s | — | — | Remote | Unmeasured |

Groq reported 132 input tokens for both models. Output counts were 198 for 20B and 240 for 120B. Total counts were 330 and 372 respectively.

On the 8 GB M1 MacBook Air, Activity Monitor showed yellow pressure during the 7B run and later green. The 4.70 GB process snapshot and Ollama's 5.21 GB loaded size measure different things. System swap increased by 1052.06 M during that run. Other processes could contribute. CPU usage and peak memory remain unmeasured.

## Manual review

All four captured time of day, location, injury and inability to drive. Both cloud models explicitly labelled the case high priority. Both local models mentioned urgency without that label.

| Model | First follow-up and reliability concerns |
|---|---|
| Qwen3 | Asked about time and the other party. Assumed another vehicle. |
| Qwen2.5 | Asked for another driver's contact and insurance details before checking safety. |
| GPT-OSS 20B | Asked for contact details or references before checking safety. |
| GPT-OSS 120B | Asked about time and police involvement. Assumed the caller was the policyholder, the vehicle was insured and another vehicle was involved. |

No response checked immediate safety first. The prompt did not explicitly require that sequence. Next, compare an explicit safety instruction against EN-01 and independently enforce safety routing in Python. Keep consequential decisions with authorised handlers.

## Reproduction and limits

Local runs used Ollama 0.40.26, Q4_K_M, a 4096-token context and a 256-token output cap. Cloud runs used Groq SDK 1.7.0, low reasoning effort and a 1024-token completion cap. All used temperature zero. Local times include model loading. Cloud times include network latency. These are single text requests, with different settings and output lengths. They cannot establish average speed, multilingual accuracy or voice latency.

From the project root, run `python benchmark_cloud.py` for an offline preview. Live mode needs python-dotenv, groq==1.7.0 and GROQ_API_KEY in the ignored .env file. Check free quota and billing settings first. Use only fictional data. Each live command sends the shared prompt to Groq with retries disabled.

```bash
python benchmark_cloud.py openai/gpt-oss-20b --live
python benchmark_cloud.py openai/gpt-oss-120b --live
```

## Follow-up experiments

The reusable Groq script repeated the original English 20B test in 0.59 seconds with 132 input and 198 output tokens. It again asked for administrative details first. This repeat is separate from the structured extraction experiment below.

### Structured extraction and safety routing

[EN-01 v2](../prompt_safety.py) asks GPT-OSS 20B for facts only. Pydantic checks the JSON structure. Python selects the priority, review urgency and next question. The English fixture and live run agreed. The [paired test](../test_multilingual.py) then sent one English and one Spanish text request to Groq.

| Expected field | EN-01 observed | ES-01 observed |
|---|---|---|
| Location | near Manchester Airport | cerca del aeropuerto de Manchester |
| Time | this morning | esta mañana |
| Driver name | null | null |
| Policyholder name | null | null |
| Injury reported | yes | yes |
| Vehicle undrivable | yes | yes |
| Everyone safe now | unknown | unknown |

Both reports matched 7/7 fields, including the missing names. Both produced HIGH priority, urgent human review and the same English question, “Is everyone somewhere safe right now?” The rule also displayed conditional 999 guidance. No alert was dispatched.

The paired check compares routing against the same Python function applied to expected facts. Separate offline assertions check the intended decision. The result covers one fictional incident in two languages. It does not measure speech recognition, translation, Spanish reply quality or general accuracy.

### Repeat the checks

Run `python -m unittest -v` offline. The recorded Mac run passed seven tests in 1.965 seconds. The Streamlit context warning did not fail the queue test. With free quota confirmed, `python test_multilingual.py --live` sends two fictional reports to Groq.

Next, test unseen scenarios with conflicting answers and explicit danger. Record cold and warm timings separately, CPU usage and failure rates before drawing capacity conclusions.

© Dinesan Salimkumar. All rights reserved for original contributions.
