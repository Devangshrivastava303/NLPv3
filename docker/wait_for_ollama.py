import os
import sys
import time

import ollama

HOST = os.getenv("OLLAMA_HOST", "http://ollama:11434")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
WAIT_ATTEMPTS = int(os.getenv("OLLAMA_WAIT_ATTEMPTS", "60"))
WAIT_SECONDS = int(os.getenv("OLLAMA_WAIT_SECONDS", "3"))
PULL_MODEL = os.getenv("OLLAMA_PULL_MODEL", "1").lower() not in {"0", "false", "no"}


def model_names(client: ollama.Client) -> list:
    data = client.list()
    return [m.get("model") for m in data.get("models", []) if m.get("model")]


def has_model(names: list, model: str) -> bool:
    return any(name == model or name.startswith(model + ":") for name in names)


def pull_model() -> None:
    print(f"Pulling {MODEL} (first run only; this may take a few minutes)...", flush=True)
    client = ollama.Client(host=HOST, timeout=None)
    last_status = None
    for part in client.pull(MODEL, stream=True):
        status = part.get("status") if hasattr(part, "get") else None
        if status and status != last_status:
            print(f"  {status}", flush=True)
            last_status = status
    print("Model pull complete.", flush=True)


def main() -> None:
    print(f"Waiting for Ollama at {HOST}...", flush=True)
    client = ollama.Client(host=HOST, timeout=30.0)

    for attempt in range(1, WAIT_ATTEMPTS + 1):
        try:
            names = model_names(client)
            if has_model(names, MODEL):
                print(f"Ollama ready; {MODEL} is available.", flush=True)
                return
            print(f"Ollama ready; {MODEL} is not installed yet.", flush=True)
            if not PULL_MODEL:
                print("Waiting for the Ollama service to install it...", flush=True)
                time.sleep(WAIT_SECONDS)
                continue
            pull_model()
            names = model_names(client)
            if has_model(names, MODEL):
                print(f"Ollama ready; {MODEL} is available.", flush=True)
                return
        except Exception as exc:
            print(f"Waiting for Ollama ({attempt}/{WAIT_ATTEMPTS}): {exc}", flush=True)

        time.sleep(WAIT_SECONDS)

    print("ERROR: Ollama or the requested model was not ready in time.", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
