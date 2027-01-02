# Phase 4 · Speech recognition trials

[Overview](../README.md) · [Roadmap](ROADMAP.md)

Run `python benchmark_speech.py` to score the five saved Turbo observations. This mode reads no recordings and makes no API requests. Run `python -m unittest -v test_benchmark_speech` for offline tests.

## Synthetic clips

The Mac trials used macOS voices Samantha, Mónica and Lekha, converted to mono 16 kHz 16-bit PCM WAV. HI-02 and HI-03 used 140 words per minute. Groq Whisper Large V3 Turbo used automatic language detection, temperature zero and no prompt. Language matched all five clips.

| Clip | Audio | Elapsed | Word error | Character error | Manual review |
|---|---:|---:|---:|---:|---|
| EN-01 | 5.82 s | 0.37 s | 0% | 0% | Injury and undrivable vehicle preserved |
| ES-01 | 6.14 s | 0.36 s | 0% | 0% | Same facts preserved |
| HI-01 | 8.28 s | 0.41 s | 14.81% | 3.20% | घायल became भायल, making injury unclear |
| HI-02 | 7.04 s | 0.42 s | 10.53% | 8.24% | Serious injury and hospital preserved, accident term garbled |
| HI-03 | 6.03 s | 0.35 s | 5.26% | 1.37% | No injury and drivable vehicle preserved |

Scores divide edit distance by reference length after case folding, NFC normalisation, punctuation replacement and whitespace collapsing. Words split on whitespace. Character counts include spaces and count Unicode code points. Timings cover one client request per clip including network time.

On HI-01, Large V3 scored 11.11% word error in 0.60 s. Turbo with explicit Hindi and vocabulary hints scored 14.81% in 0.43 s. Both missed the injury word. HI-02 changed both wording and speed, so the cause remains uncertain. Confirm unclear injury information with a human. These clips cannot establish real-world reliability.

## Optional live comparison

Only use fictional clips. With a configured GROQ_API_KEY, `python benchmark_speech.py HI-01 --live --model whisper-large-v3` sends test_audio/HI-01.wav to Groq and consumes quota. The script prints the transcript and leaves source audio on disk. Git ignore rules prevent accidental staging of untracked clips but do not delete them. No transcript is written to Neon.

## Live FastAPI checks

These are separate manual [endpoint](API.md#speech-input) observations. Offline scoring above still uses the original five trials. Each row represents one synthetic upload to Whisper Large V3 Turbo.

| Clip | Voice or condition | Audio (s) | Processing (s) | WER | CER |
|---|---|---:|---:|---:|---:|
| EN-01 | Samantha | 5.82 | 0.418 | 0% | 0% |
| EN-NOISE-01 | Samantha, 10 dB target | 5.82 | 0.290 | 5.26% | 0.98% |
| ES-01 | Mónica, Spain | 6.14 | 0.307 | 0% | 0% |
| ES-MX-01 | Paulina, Mexico | 7.97 | 0.361 | 0% | 0% |
| HI-01 | Lekha | 8.28 | 0.356 | 14.81% | 3.20% |

Both Spanish voices read the same script. For the noise trial, NumPy 2.4.6 generated Gaussian noise with seed 42. Noise RMS was scaled to signal RMS divided by √10. The mix was scaled to prevent clipping before conversion to 16-bit PCM. This models hiss only.

The noisy transcript changed “Someone hit my car” to “Someone hid my car”. Location, injury and vehicle condition survived. The Hindi API trial repeated the injury error. Confirm the event and injury details with the caller even when overall word error is low. These single runs cannot establish relative speed or reliability across accents.

## Privacy checks and remaining work

The local API returned 422 with cloud permission disabled. Offline tests verified upload stream closure after success and rejection. A separate temporary-directory test removed a copy and preserved the original. Git ignored 13 local recordings. None of these checks establishes secure erasure or provider retention. Use fictional audio only.

Pending work includes local whisper.cpp Base, repeated measurements, more speakers and realistic noise conditions.

© Dinesan Salimkumar. All rights reserved for original contributions.
