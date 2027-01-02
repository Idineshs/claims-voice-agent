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

Remaining evaluation includes local Whisper, noise and accent variation, repeated timings and deletion checks.

© Dinesan Salimkumar. All rights reserved for original contributions.
