#!/bin/sh
set -eu

cd /app

if [ ! -f data/output/chunks.json ]; then
  echo "chunks.json not found; processing documents..."
  python src/text_processor.py
fi

if [ ! -f models/faiss_index/index.faiss ] || [ ! -f models/faiss_index/chunks.pkl ]; then
  echo "FAISS index not found; building..."
  python src/rag_engine.py build
fi

if [ "${START_APP_BEFORE_OLLAMA:-0}" = "1" ]; then
  python docker/wait_for_ollama.py &
else
  python docker/wait_for_ollama.py
fi

PORT="${PORT:-8501}"

exec streamlit run app/streamlit_app.py \
  --server.address=0.0.0.0 \
  --server.port="$PORT" \
  --server.headless=true \
  --browser.gatherUsageStats=false
