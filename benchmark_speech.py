# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Score recorded synthetic trials offline. Only --live sends a clip to Groq."""
import argparse
from pathlib import Path
from time import perf_counter
import unicodedata
import wave

ROOT = Path(__file__).resolve().parent
MODELS = ("whisper-large-v3-turbo", "whisper-large-v3")
# Reference, observed Turbo transcript (None means same words), elapsed seconds.
CASES = {
    "EN-01": ("Someone hit my car this morning near Manchester Airport. My wife is injured and my car cannot be driven.", None, 0.37),
    "ES-01": ("Alguien golpeó mi coche esta mañana cerca del aeropuerto de Manchester. Mi esposa está herida y mi coche no se puede conducir.", None, 0.36),
    "HI-01": ("आज सुबह मैनचेस्टर एयरपोर्ट के पास किसी ने मेरी कार को टक्कर मार दी। मेरी पत्नी घायल है और मेरी कार चलाने की स्थिति में नहीं है।",
              "आज सुबह मैंचेस्टर एयरपोर्ट के पास किसी ने मेरी कार को तक्कर मार दी. मेरी पत्नी भायल है और मेरी कार चलाने की स्थिती में नहीं है.", 0.41),
    "HI-02": ("मेरी कार का एक्सीडेंट हो गया है। मेरी पत्नी को गंभीर चोट लगी है। उसे अस्पताल ले जाना है।",
              "मेरी कार का एकशी देन्थ हो गया है, मेरी पत्नी को गंभीर चोट लगी है, उसे अस्पताल ले जाना है।", 0.42),
    "HI-03": ("मेरी कार की टक्कर हो गई है। किसी को भी चोट नहीं लगी है। मेरी कार चल सकती है।",
              "मेरी कार की तक्कर हो गई है, किसी को भी चोट नहीं लगी है, मेरी कार चल सकती है.", 0.35),
}


def normalise(text):
    text = unicodedata.normalize("NFC", text.casefold())
    clean = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return " ".join(clean.split())


def error_rate(reference, actual):
    """Minimum insertions, deletions and substitutions per reference unit."""
    if not reference:
        raise ValueError("Empty reference")
    row = list(range(len(actual) + 1))
    for i, left in enumerate(reference, 1):
        new = [i]
        for j, right in enumerate(actual, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j-1] + (left != right)))
        row = new
    return 100 * row[-1] / len(reference)


def scores(reference, actual):
    a, b = normalise(reference), normalise(actual)
    return error_rate(a.split(), b.split()), error_rate(a, b)


def transcribe(case, model):
    from dotenv import load_dotenv
    from groq import Groq
    load_dotenv(ROOT / ".env")
    path = ROOT / "test_audio" / (case + ".wav")
    with wave.open(str(path), "rb") as clip:
        if (clip.getnchannels(), clip.getframerate(), clip.getsampwidth()) != (1, 16000, 2):
            raise ValueError("Expected mono 16 kHz 16-bit PCM")
    with Groq(max_retries=0, timeout=30) as client, path.open("rb") as audio:
        start = perf_counter()
        result = client.audio.transcriptions.create(
            file=audio, model=model, response_format="verbose_json", temperature=0
        )
        elapsed = perf_counter() - start
    print(model, result.language, result.text)
    return result.text, elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", choices=CASES)
    parser.add_argument("--live", action="store_true", help="Upload one fictional WAV to Groq")
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args()
    if args.live and not args.case:
        parser.error("Select one case for a live request")
    if args.model and not args.live:
        parser.error("--model requires --live")
    if not args.live:
        print("Offline | recorded Turbo results | no upload")
    for case in ([args.case] if args.case else CASES):
        reference, actual, elapsed = CASES[case]
        if args.live:
            try:
                actual, elapsed = transcribe(case, args.model or MODELS[0])
            except Exception as exc:
                parser.exit(1, f"Transcription failed ({type(exc).__name__}). Check WAV, credentials and quota.\n")
        wer, cer = scores(reference, reference if actual is None else actual)
        print(f"{case} | WER {wer:.2f}% | CER {cer:.2f}% | {elapsed:.2f}s")


if __name__ == "__main__":
    main()
