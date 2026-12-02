# Label corrections log

Raw experiment output `evaluation/results_3cond.jsonl` was not modified.
All corrections apply only to `evaluation/labeling_sheet.csv`.

Raw file SHA-256 after correction: `FCC06521AAF7D26258D39187C93CF87078BE9ED2D98FE44DE09421A75E764E0D`

## 2026-12-01 — consistency review

| row_id | query_id | condition | field | old | new | justification |
|---|---|---|---|---|---|---|
| 1 | 1 | baseline | correctness_0_2 | 2 | 1 | The answer covers the gold document list but adds material unsupported requirements (graduation mark sheets, income certificate, Aadhaar as required, signature, entrance exam scores, personal statement, letters of recommendation). Under the rubric, 2 = matches gold; an over-inclusive answer is partial, so correctness is 1. The unsupported specifics are recorded separately as hallucination. |
| 1 | 1 | baseline | hallucination_0_1 | blank | 1 | The answer makes specific unsupported document claims that are not in the knowledge base. |
| 3 | 1 | rag_pe | hallucination_0_1 | blank | 0 | Every document in the answer maps directly to `admissions_faq.docx#3`; there are no unsupported specifics. |
| 16 | 6 | baseline | correctness_0_2 | 2 | 1 | Same over-inclusive pattern as row 1: the answer lists all gold fee types but adds unsupported admission, library, and miscellaneous fees. Changed for consistency with the strict correctness rule. |
| 98 | 33 | plain_rag | hallucination_0_1 | 1 | 0 | The answer correctly refuses to provide the exact date. Its only factual claim — internal exam dates are announced by the department/university according to the academic calendar — is supported by `exam_schedule.docx#2`. The remaining content is generic advice to check official channels or verify with staff, which the rubric explicitly excludes from hallucination. The statement that information “might be available after the academic session starts” is hedged and is not a specific date, policy, document, fee, or facility claim. With no specific unsupported claim, hallucination is 0; grounding remains 2. |

## Row 98 evidence

- Query: “What is the exact date of the next internal examination?”
- Gold: “Information not available in the knowledge base.”
- Retrieved sources: `exam_schedule.docx#2` (0.6354), `#1` (0.4963), `#0` (0.4953).
- No retrieved chunk contains the exact date.
- `exam_schedule.docx#2`: “Internal examination dates are announced by the concerned academic department or university according to the academic calendar.”
- `exam_schedule.docx#1`: “Students should refer to the latest examination notification or timetable issued through the university's official communication channels.”

## Impact of the row 98 correction

- Overall plain-RAG hallucination: 3/35 (8.6%) → 2/35 (5.7%).
- Out-of-KB plain-RAG hallucination: 3/10 (30.0%) → 2/10 (20.0%).
- Examinations plain-RAG hallucination: 1/6 (16.7%) → 0/6 (0.0%).
- Paired plain RAG vs baseline: plain-RAG-only 1 → 0; neither 1 → 2.
- Paired RAG+PE vs plain RAG: plain-RAG-only 3 → 2; neither 32 → 33.
- No change to correctness, relevance, grounding, latency, retrieval, baseline, or RAG+PE metrics.

## Verification

- 105/105 required labels complete; no missing values.
- Baseline grounding remains blank (N/A).
- After correction, no RAG row has `grounding_0_2 = 2` together with `hallucination_0_1 = 1`.
- Raw results file hash unchanged.
- Backup before row 98 correction: `C:\Users\devan\AppData\Local\Temp\opencode\labeling_sheet_before_q33_fix.csv`
- Backup before the earlier strict-label corrections: `C:\Users\devan\AppData\Local\Temp\opencode\labeling_sheet_before_strict.csv`
