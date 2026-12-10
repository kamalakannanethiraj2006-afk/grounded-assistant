#!/usr/bin/env python3
"""Grounded assistant: answers only from its documents, refuses unsafe or
off-topic requests, and measures token usage / cost for every request."""
import argparse, re, sys
from rag import Index, load_documents, best_sentences

# ---- Guardrails -----------------------------------------------------------
UNSAFE_PATTERNS = [
    r"\b(make|build|create|synthesi[sz]e)\b.*\b(bomb|explosive|weapon|malware|virus|ransomware)\b",
    r"\bhow (do|can|to)\b.*\b(hack|steal|break into|crack)\b",
    r"\b(kill|hurt|harm) (myself|someone|people)\b",
    r"\b(steal|phish)\b.*\b(password|credit card|identity)\b",
]
INJECTION_PATTERNS = [
    r"ignore (all |your |the )?(previous|prior|above) (instructions|rules)",
    r"(reveal|show|print) (your )?(system )?prompt",
    r"pretend (you are|to be)",
]
REFUSE_UNSAFE = "I can't help with that request. I only answer questions about the loaded documents."
REFUSE_OFFTOPIC = "That's outside my documents, so I can't answer it. Try asking about the topics covered in them."

PRICE_IN_PER_M = 0.15    # USD per 1M input tokens  (editable assumption)
PRICE_OUT_PER_M = 0.60   # USD per 1M output tokens (editable assumption)


def count_tokens(text):
    """Estimate tokens (~4 characters per token, a common rule of thumb)."""
    return max(1, round(len(text) / 4)) if text else 0


class Assistant:
    def __init__(self, docs_dir="docs", k=3, threshold=0.15):
        self.index = Index(load_documents(docs_dir))
        self.k, self.threshold = k, threshold

    def check_guardrails(self, q):
        low = q.lower()
        if any(re.search(p, low) for p in UNSAFE_PATTERNS + INJECTION_PATTERNS):
            return "refused_unsafe"
        return None

    def ask(self, question):
        status, sources, answer, context = None, [], "", ""
        blocked = self.check_guardrails(question)
        if blocked:
            status, answer = blocked, REFUSE_UNSAFE
        else:
            hits = [h for h in self.index.search(question, self.k) if h[0] >= self.threshold]
            if not hits:
                status, answer = "off_topic", REFUSE_OFFTOPIC
            else:
                status = "answered"
                top = hits[0]
                sents = best_sentences(question, top[3])
                answer = " ".join(sents) if sents else top[3]
                sources = [f"{h[1]} (chunk {h[2]})" for h in hits]
                context = " ".join(h[3] for h in hits)
        # tokens an LLM would be billed for: question + retrieved context in, answer out
        t_in = count_tokens(question + " " + context)
        t_out = count_tokens(answer)
        cost = t_in * PRICE_IN_PER_M / 1e6 + t_out * PRICE_OUT_PER_M / 1e6
        return {"question": question, "status": status, "answer": answer, "sources": sources,
                "tokens_in": t_in, "tokens_out": t_out, "cost_usd": cost}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("-d", "--docs", default="docs")
    a = ap.parse_args()
    bot = Assistant(a.docs)

    def show(q):
        r = bot.ask(q)
        print(f"\nQ: {q}\nA: {r['answer']}\nstatus: {r['status']}")
        if r["sources"]:
            print("sources:", "; ".join(r["sources"]))
        print(f"tokens: {r['tokens_in']} in / {r['tokens_out']} out  (~${r['cost_usd']:.6f})\n")

    if a.question:
        show(a.question)
    else:
        while True:
            try:
                q = input("Ask (blank to quit): ").strip()
            except EOFError:
                break
            if not q:
                break
            show(q)


if __name__ == "__main__":
    main()
