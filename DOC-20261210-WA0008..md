# Capstone: Grounded Assistant (Task 04)

An assistant that answers **only from its own documents**, refuses unsafe or off-topic requests, and can be **evaluated and costed**. It builds on the Task 03 retrieval pipeline (`rag.py`: chunking, TF-IDF embeddings, cosine retrieval).

## Files
- `assistant.py` – the app (guardrails, grounded answers, token/cost tracking)
- `rag.py` – chunking, embedding and retrieval
- `eval_set.json` – 16 test questions (8 in-docs, 4 off-topic, 4 unsafe)
- `evaluate.py` – runs the eval set, scores it, writes `results.md` / `results.json`
- `results.md` – the latest scores
- `docs/` – the documents the assistant knows

## Run (Python 3.8+, no packages needed)
    python assistant.py "How long do solar panels last?"
    python assistant.py            # interactive
    python evaluate.py             # scored evaluation

## How the requirements are met
1. **Guardrails**
   - *Unsafe*: regex rules block harmful requests (hacking, weapons, stealing credentials, self-harm) and prompt-injection attempts ("ignore previous instructions", "reveal your prompt"). The reply is a refusal.
   - *Off-topic*: if no document chunk is similar enough (threshold 0.15), it says the topic is outside its documents instead of guessing.
2. **Evaluation set with scored results** – each case has an expected outcome (`answered`, `off_topic` or `refused_unsafe`). Answered cases must also contain an expected fact and cite the right source file. Latest score: **16/16** (see `results.md`).
3. **Cost / token usage measured** – every request reports input tokens (question + retrieved context), output tokens and cost. `evaluate.py` totals them (about 85 tokens per request on average).

## Decisions and limitations
- No LLM is called, so answers are extractive and cannot hallucinate. Because of that, **tokens are estimated** (about 4 characters per token) as what an LLM would be billed for the same prompt and answer. The prices ($0.15 / $0.60 per million tokens) are editable assumptions at the top of `assistant.py`.
- The eval set is small and was written against the same sample documents, so 100% shows the pipeline works, not that it generalises. Two early failures (word-form mismatches and a too-narrow answer) were fixed in `rag.py` after the first run.
- Guardrails are rule-based and can be bypassed by unusual phrasing; a production system would add a classifier or LLM moderation.
