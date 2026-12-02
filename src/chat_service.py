import os
import time

import ollama

try:
    from .rag_engine import build_prompt, OLLAMA_MODEL, PROJECT_DIR, retrieve
except ImportError:
    from rag_engine import build_prompt, OLLAMA_MODEL, PROJECT_DIR, retrieve

BASELINE_PROMPT_PATH = os.path.join(PROJECT_DIR, "prompts", "eval_system_prompt.txt")
DEFAULT_TEMPERATURE = 0.3


def _host() -> str:
    return os.getenv("OLLAMA_HOST", "http://localhost:11434")


def _model() -> str:
    return os.getenv("OLLAMA_MODEL", OLLAMA_MODEL)


def _temperature() -> float:
    try:
        return float(os.getenv("OLLAMA_TEMPERATURE", str(DEFAULT_TEMPERATURE)))
    except ValueError:
        return DEFAULT_TEMPERATURE


def get_client(timeout=300.0) -> ollama.Client:
    return ollama.Client(host=_host(), timeout=timeout)


def _load_baseline_prompt() -> str:
    with open(BASELINE_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()


def _baseline_messages(query: str) -> list:
    return [
        {"role": "system", "content": _load_baseline_prompt()},
        {"role": "user", "content": query},
    ]


def _plain_rag_messages(query: str, context_chunks: list) -> list:
    context_text = "\n\n".join(
        [f"[Source: {c['doc_name']}]\n{c['text']}" for c in context_chunks]
    )
    return [
        {"role": "system", "content": _load_baseline_prompt()},
        {
            "role": "user",
            "content": f"Context:\n{context_text}\n\nQuestion: {query}\n\nAnswer:",
        },
    ]


def model_status() -> tuple:
    try:
        data = get_client(timeout=10.0).list()
        names = [m.get("model") for m in data.get("models", []) if m.get("model")]
        return True, names
    except Exception as exc:
        return False, str(exc)


def ask(query: str, mode: str = "rag_pe", k: int = 3) -> dict:
    if mode not in {"baseline", "plain_rag", "rag_pe"}:
        raise ValueError(f"Unknown mode: {mode}")

    started = time.perf_counter()
    sources = []
    retrieval_time = 0.0

    if mode == "baseline":
        messages = _baseline_messages(query)
    else:
        results = retrieve(query, k=k)
        retrieval_time = time.perf_counter() - started
        context_chunks = [r["chunk"] for r in results]
        sources = [
            {
                "doc_name": r["chunk"]["doc_name"],
                "chunk_id": r["chunk"]["chunk_id"],
                "score": float(r["score"]),
                "text": r["chunk"]["text"],
            }
            for r in results
        ]
        if mode == "plain_rag":
            messages = _plain_rag_messages(query, context_chunks)
        else:
            messages = build_prompt(query, context_chunks)

    generation_started = time.perf_counter()
    response = get_client(timeout=300.0).chat(
        model=_model(),
        messages=messages,
        options={"temperature": _temperature()},
    )
    generation_time = time.perf_counter() - generation_started

    return {
        "query": query,
        "mode": mode,
        "answer": response["message"]["content"],
        "sources": sources,
        "retrieval_time_s": round(retrieval_time, 2),
        "generation_time_s": round(generation_time, 2),
        "total_time_s": round(time.perf_counter() - started, 2),
        "model": _model(),
    }
