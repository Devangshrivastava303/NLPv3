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

python docker/wait_for_ollama.py

exec streamlit run app/streamlit_app.py \
  --server.address=0.0.0.0 \
  --server.port=8501 \
  --server.headless=true \
  --browser.gatherUsageStats=false
