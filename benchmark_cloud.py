# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Preview EN-01 offline or explicitly send one synthetic prompt to Groq."""
import argparse
import os
from pathlib import Path
from time import perf_counter

from benchmark_local import PROMPT

MODELS = ("openai/gpt-oss-20b", "openai/gpt-oss-120b")


def benchmark(client, model):
    start = perf_counter()
    result = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": PROMPT}],
        temperature=0, reasoning_effort="low", max_completion_tokens=1024,
    )
    elapsed = perf_counter() - start
    choice = result.choices[0]
    print(choice.message.content or "[No answer returned]")
    print(f"Elapsed: {elapsed:.2f} s | Finish: {choice.finish_reason}")
    if result.usage:
        usage = result.usage
        print(f"Tokens: {usage.prompt_tokens} input, {usage.completion_tokens} output, "
              f"{usage.total_tokens} total")
    if choice.finish_reason != "stop" or not choice.message.content:
        raise SystemExit("Incomplete response. Exclude from quality scoring.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS, nargs="?", default=MODELS[0])
    parser.add_argument("--live", action="store_true", help="Use one Groq request")
    args = parser.parse_args()
    print(f"EN-01 | {args.model}")
    if not args.live:
        print("Offline preview. No API request.")
        print(PROMPT)
        return

    from dotenv import load_dotenv
    from groq import Groq, APIError, RateLimitError

    load_dotenv(Path(__file__).with_name(".env"))
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("Missing GROQ_API_KEY. Check the local .env file.")
    try:
        with Groq(max_retries=0, timeout=30, base_url="https://api.groq.com") as client:
            benchmark(client, args.model)
    except RateLimitError:
        raise SystemExit("Groq limit reached. Stop and check the free quota.") from None
    except APIError as error:
        raise SystemExit(f"Groq request failed: {type(error).__name__}") from None


if __name__ == "__main__":
    main()
