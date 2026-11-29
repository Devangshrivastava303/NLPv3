import os
import csv
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
RESULTS_PATH = os.path.join(PROJECT_DIR, "evaluation", "results_3cond.jsonl")
OUTPUT_PATH = os.path.join(PROJECT_DIR, "evaluation", "labeling_sheet.csv")

CONDITIONS = ["baseline", "plain_rag", "rag_pe"]
FIELDNAMES = [
    "row_id",
    "query_id",
    "query",
    "category",
    "answer_in_kb",
    "run",
    "condition",
    "generated_answer",
    "gold_answer",
    "gold_source",
    "retrieved_sources",
    "correctness_0_2",
    "relevance_0_2",
    "grounding_0_2",
    "hallucination_0_1",
    "notes",
]


def load_run1(path: str) -> list:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("run", 1) == 1:
                records.append(record)
    return records


def format_sources(sources: list) -> str:
    return "; ".join(
        f"{s['doc_name']}#{s['chunk_id']} ({s['score']:.4f})" for s in sources
    )


def main():
    records = load_run1(RESULTS_PATH)
    records.sort(key=lambda r: r["id"])

    rows = []
    row_id = 0
    for record in records:
        for condition in CONDITIONS:
            row_id += 1
            rows.append(
                {
                    "row_id": row_id,
                    "query_id": record["id"],
                    "query": record["query"],
                    "category": record["category"],
                    "answer_in_kb": record["answer_in_kb"],
                    "run": record.get("run", 1),
                    "condition": condition,
                    "generated_answer": record.get(f"{condition}_answer", ""),
                    "gold_answer": record.get("gold_answer", ""),
                    "gold_source": record.get("gold_source") or "",
                    "retrieved_sources": format_sources(
                        record.get(f"{condition}_sources", [])
                    ),
                    "correctness_0_2": "",
                    "relevance_0_2": "",
                    "grounding_0_2": "",
                    "hallucination_0_1": "",
                    "notes": "",
                }
            )

    query_ids = sorted({record["id"] for record in records})
    if len(records) != 35:
        raise SystemExit(f"Expected 35 run-1 records, got {len(records)}")
    if len(rows) != 105:
        raise SystemExit(f"Expected 105 rows, got {len(rows)}")
    for query_id in query_ids:
        conditions = sorted(row["condition"] for row in rows if row["query_id"] == query_id)
        if conditions != sorted(CONDITIONS):
            raise SystemExit(
                f"Query {query_id} has conditions {conditions}, expected {sorted(CONDITIONS)}"
            )

    with open(OUTPUT_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows for {len(query_ids)} queries to {OUTPUT_PATH}")
    print(f"Conditions per query: {len(CONDITIONS)}")
    print(f"Columns: {len(FIELDNAMES)}")


if __name__ == "__main__":
    main()
