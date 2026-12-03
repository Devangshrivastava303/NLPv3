#!/bin/sh
set -eu

MODEL="${OLLAMA_MODEL:-llama3.2}"
LOCAL_HOST="127.0.0.1:11434"

export OLLAMA_HOST=0.0.0.0:11434

ollama serve &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

attempts=0
until OLLAMA_HOST="$LOCAL_HOST" ollama list >/dev/null 2>&1; do
  attempts=$((attempts + 1))
  if [ "$attempts" -ge 120 ]; then
    echo "ERROR: Ollama did not start in time." >&2
    exit 1
  fi
  sleep 2
done

if ! OLLAMA_HOST="$LOCAL_HOST" ollama show "$MODEL" >/dev/null 2>&1; then
  echo "Pulling ${MODEL}..."
  OLLAMA_HOST="$LOCAL_HOST" ollama pull "$MODEL"
fi

wait "$SERVER_PID"
