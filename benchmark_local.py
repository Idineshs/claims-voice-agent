# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Phase 1: one fictional English claim, one local model, one cold request."""
import argparse
import json
import subprocess
from time import perf_counter
from urllib.request import Request, urlopen

PROMPT = """You are a UK motor insurance claims assistant.

A customer says:
"Someone hit my car this morning near Manchester Airport.
My wife is injured and my car cannot be driven."

Identify the important claim details, suggest a priority
and ask the customer one appropriate follow-up question.
Do not invent missing information."""


def api(endpoint, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request("http://127.0.0.1:11434/api/" + endpoint, data=data,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=180) as response:
        return json.load(response)


def swap():
    try:
        return subprocess.check_output(
            ["/usr/sbin/sysctl", "vm.swapusage"], text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def benchmark(model):
    if api("ps")["models"]:
        raise SystemExit("A model is already loaded. Check ollama ps and retry when empty.")
    print("Ollama", api("version")["version"], "|", model, "| prompt EN-01")
    print("System swap before:", swap())
    payload = {"model": model, "messages": [{"role": "user", "content": PROMPT}],
               "stream": False, "keep_alive": "1m",
               "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256}}
    if model == "qwen3:1.7b":
        payload["think"] = False

    start = perf_counter()
    result = api("chat", payload)
    elapsed = perf_counter() - start
    try:
        print(result["message"]["content"])
        print("Finish reason:", result.get("done_reason", "unknown"))
        print(f"Elapsed including load: {elapsed:.2f} s")
        print(f"Model load: {result['load_duration'] / 1e9:.2f} s")
        seconds = result["eval_duration"] / 1e9
        if seconds:
            print(f"Generation: {result['eval_count'] / seconds:.2f} tokens/s")
        print("System swap after:", swap())
        for item in api("ps")["models"]:
            if item["name"] == model:
                print(f"Ollama loaded size: {item['size'] / 1e9:.2f} GB")
                break
        else:
            print("Loaded size unavailable")
    finally:
        api("generate", {"model": model, "keep_alive": 0, "stream": False})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", default="qwen3:1.7b",
                        choices=["qwen3:1.7b", "qwen2.5:7b"])
    try:
        benchmark(parser.parse_args().model)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Benchmark error: {error}. Check ollama ps.") from error
