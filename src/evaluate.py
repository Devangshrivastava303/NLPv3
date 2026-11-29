import os
import json
import time
import ollama
from rag_engine import retrieve, build_prompt, OLLAMA_MODEL, TOP_K, PROJECT_DIR

QUERIES_PATH = os.path.join(PROJECT_DIR, "testing", "test_queries.json")
BASELINE_PROMPT_PATH = os.path.join(PROJECT_DIR, "prompts", "eval_system_prompt.txt")
OUT_DIR = os.path.join(PROJECT_DIR, "evaluation")
RESULTS_PATH = os.path.join(OUT_DIR, "results_3cond.jsonl")
TEMPERATURE = 0.3
N_RUNS = 3
WARMUP_QUERIES = ["What is the name of the university?", "How can I contact the admission office?"]
CONDITIONS = ["baseline", "plain_rag", "rag_pe"]
CONDITION_LABELS = {
    "baseline": "Baseline (no RAG)",
    "plain_rag": "Plain RAG",
    "rag_pe": "RAG + Prompt Engineering",
}
OLLAMA_OPTIONS = {"temperature": TEMPERATURE}


def load_queries() -> list:
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_baseline_prompt() -> str:
    with open(BASELINE_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()


def build_baseline_messages(query: str) -> list:
    return [
        {"role": "system", "content": load_baseline_prompt()},
        {"role": "user", "content": query},
    ]


def build_plain_rag_messages(query: str, context_chunks: list) -> list:
    context_text = "\n\n".join(
        [f"[Source: {c['doc_name']}]\n{c['text']}" for c in context_chunks]
    )
    return [
        {"role": "system", "content": load_baseline_prompt()},
        {
            "role": "user",
            "content": f"Context:\n{context_text}\n\nQuestion: {query}\n\nAnswer:",
        },
    ]


def run_baseline(query: str) -> dict:
    messages = build_baseline_messages(query)
    t0 = time.time()
    response = ollama.chat(model=OLLAMA_MODEL, messages=messages, options=OLLAMA_OPTIONS)
    generation_time = time.time() - t0
    return {
        "answer": response["message"]["content"],
        "sources": [],
        "retrieval_time_s": 0.0,
        "generation_time_s": round(generation_time, 2),
        "total_time_s": round(generation_time, 2),
    }


def _run_rag(query: str, message_builder) -> dict:
    t0 = time.time()
    results = retrieve(query, k=TOP_K)
    retrieval_time = time.time() - t0

    context_chunks = [r["chunk"] for r in results]
    messages = message_builder(query, context_chunks)

    t1 = time.time()
    response = ollama.chat(model=OLLAMA_MODEL, messages=messages, options=OLLAMA_OPTIONS)
    generation_time = time.time() - t1
    total_time = time.time() - t0

    sources = [
        {
            "doc_name": r["chunk"]["doc_name"],
            "chunk_id": r["chunk"]["chunk_id"],
            "score": r["score"],
        }
        for r in results
    ]
    return {
        "answer": response["message"]["content"],
        "sources": sources,
        "retrieval_time_s": round(retrieval_time, 2),
        "generation_time_s": round(generation_time, 2),
        "total_time_s": round(total_time, 2),
    }


def run_plain_rag(query: str) -> dict:
    return _run_rag(query, build_plain_rag_messages)


def run_rag_pe(query: str) -> dict:
    return _run_rag(query, build_prompt)


CONDITION_FUNCS = {
    "baseline": run_baseline,
    "plain_rag": run_plain_rag,
    "rag_pe": run_rag_pe,
}


def get_condition_order(seed: int) -> list:
    shift = seed % len(CONDITIONS)
    return CONDITIONS[shift:] + CONDITIONS[:shift]


def load_done_keys() -> set:
    done = set()
    if not os.path.exists(RESULTS_PATH):
        return done
    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if any(f"{c}_error" in record for c in CONDITIONS):
                continue
            if all(record.get(f"{c}_answer") for c in CONDITIONS):
                done.add((record["id"], record.get("run", 1)))
    return done


def warmup() -> None:
    print("Warming up model and retrieval resources...")
    for query in WARMUP_QUERIES:
        for name in CONDITIONS:
            try:
                CONDITION_FUNCS[name](query)
            except Exception as exc:
                print(f"  warmup failed for {name}: {exc}")
    print("Warm-up complete.")


def main():
    queries = load_queries()
    os.makedirs(OUT_DIR, exist_ok=True)
    warmup()
    done_keys = load_done_keys()

    total_jobs = len(queries) * N_RUNS
    pending = [
        (q, run)
        for q in queries
        for run in range(1, N_RUNS + 1)
        if (q["id"], run) not in done_keys
    ]
    print(
        f"Queries: {len(queries)} | Runs: {N_RUNS} | Jobs: {total_jobs} | "
        f"Done: {len(done_keys)} | Pending: {len(pending)}"
    )

    with open(RESULTS_PATH, "a", encoding="utf-8") as f:
        for q, run in pending:
            print(f"[id {q['id']} run {run}/{N_RUNS}] {q['query']}")
            order = get_condition_order(q["id"] + run)

            outputs = {}
            for name in order:
                try:
                    outputs[name] = CONDITION_FUNCS[name](q["query"])
                except Exception as exc:
                    outputs[name] = {
                        "answer": "",
                        "sources": [],
                        "retrieval_time_s": 0.0,
                        "generation_time_s": 0.0,
                        "total_time_s": 0.0,
                        "error": str(exc),
                    }

            record = {
                "id": q["id"],
                "run": run,
                "query": q["query"],
                "category": q["category"],
                "answer_in_kb": q["answer_in_kb"],
                "expected_doc": q.get("expected_doc"),
                "gold_answer": q.get("gold_answer"),
                "gold_source": q.get("gold_source"),
                "condition_order": order,
            }
            for name in CONDITIONS:
                out = outputs[name]
                record[f"{name}_answer"] = out["answer"]
                record[f"{name}_sources"] = out["sources"]
                record[f"{name}_retrieval_time_s"] = out["retrieval_time_s"]
                record[f"{name}_generation_time_s"] = out["generation_time_s"]
                record[f"{name}_total_time_s"] = out["total_time_s"]
                record[f"{name}_answer_words"] = len(out["answer"].split())
                if "error" in out:
                    record[f"{name}_error"] = out["error"]

            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            summary = " | ".join(
                f"{name}={outputs[name]['total_time_s']}s" for name in CONDITIONS
            )
            print(f"      {summary}")

    print(f"\nDone. Results saved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
