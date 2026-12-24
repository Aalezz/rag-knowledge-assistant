"""Measure retrieval on questions about Saudi regulations.

Data: ArabLegalEval (arXiv:2408.07983), downloaded at a pinned commit and
not redistributed here because its repository carries no licence file. Each
question was generated from one regulation passage; that passage is the only
correct answer. Generated questions reuse the passage's wording, which favours
lexical search, so read the scores as a comparison between methods and not as
accuracy on real users' questions.

    python -m evals.run_retrieval    # lexical methods, CPU only
    python -m evals.run_retrieval --dense intfloat/multilingual-e5-small
"""
import argparse
import csv
import hashlib
import json
import random
import statistics
import time
import urllib.request
from pathlib import Path

from app.core.retrieval.bm25 import BM25Index
from app.core.retrieval.hybrid import reciprocal_rank_fusion
from app.core.text.arabic import normalize, tokenize

COMMIT = "7e9530039324a45cf7b585b618663e3359ed589c"
URL = f"https://raw.githubusercontent.com/Thiqah/ArabLegalEval/{COMMIT}/data/benchmarkMCQs/MCQs.csv"
CACHE = Path(__file__).parent / ".cache" / "MCQs.csv"
RESULTS = Path(__file__).parent / "results" / "retrieval.json"
K = 10


def load() -> tuple[dict[str, str], list[tuple[str, str]]]:
    if not CACHE.exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, CACHE)
    corpus: dict[str, str] = {}
    gold: dict[str, set[str]] = {}
    with CACHE.open(encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            passage, question = row["Context"].strip(), row["Question"].strip()
            if not passage or not question:
                continue
            pid = hashlib.sha1(normalize(passage).encode()).hexdigest()[:16]
            corpus.setdefault(pid, passage)
            gold.setdefault(question, set()).add(pid)
    # A question attached to more than one passage has no single right answer.
    return corpus, sorted((q, next(iter(p))) for q, p in gold.items() if len(p) == 1)


def evaluate(search, queries) -> dict:
    ranks, started = [], time.perf_counter()
    for question, target in queries:
        ids = search(question)
        ranks.append(ids.index(target) + 1 if target in ids else 0)
    elapsed = time.perf_counter() - started
    hits5 = [1.0 if 0 < r <= 5 else 0.0 for r in ranks]
    rng = random.Random(0)
    boot = sorted(statistics.fmean(rng.choices(hits5, k=len(hits5))) for _ in range(300))
    return {
        "recall@1": round(sum(r == 1 for r in ranks) / len(ranks), 4),
        "recall@5": round(statistics.fmean(hits5), 4),
        "recall@5_ci95": [round(boot[7], 4), round(boot[292], 4)],
        "recall@10": round(sum(r > 0 for r in ranks) / len(ranks), 4),
        "mrr@10": round(sum(1 / r for r in ranks if r) / len(ranks), 4),
        "ms_per_query": round(1000 * elapsed / len(ranks), 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dense", nargs="*", default=[], help="sentence-transformers model names")
    parser.add_argument("--limit", type=int, default=0, help="use only the first N questions")
    parser.add_argument("--min-recall-at-5", type=float, default=0, help="fail below this recall")
    args = parser.parse_args()

    corpus, queries = load()
    queries = queries[: args.limit or None]
    print(f"{len(corpus)} passages, {len(queries)} questions")

    tokenizers = {
        "bm25, split on spaces": str.split,
        "bm25, normalised": lambda text: tokenize(text, stem=False),
        "bm25, normalised + light stemming": tokenize,
    }
    methods = {}
    for name, tokenizer in tokenizers.items():
        index = BM25Index(tokenizer=tokenizer)
        index.add(corpus.items())
        methods[name] = lambda q, index=index: [i for i, _ in index.search(q, K)]
    best = BM25Index()
    best.add(corpus.items())

    if args.dense:
        from evals.dense import DenseSearch

        for model in args.dense:
            dense = DenseSearch(model, corpus, [q for q, _ in queries])
            methods[f"dense, {model}"] = lambda q, d=dense: d.search(q, K)
            methods[f"hybrid (RRF), {model}"] = lambda q, d=dense: [
                i for i, _ in reciprocal_rank_fusion([[i for i, _ in best.search(q, 50)], d.search(q, 50)])
            ][:K]

    report = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    if report.get("questions") != len(queries):
        report = {}
    report.update(dataset="ArabLegalEval MCQs", commit=COMMIT, passages=len(corpus), questions=len(queries))
    for name, search in methods.items():
        report.setdefault("methods", {})[name] = scores = evaluate(search, queries)
        print(f"{name:45} {scores}")
    RESULTS.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    shipped = report["methods"]["bm25, normalised + light stemming"]["recall@5"]
    if shipped < args.min_recall_at_5:
        raise SystemExit(f"recall@5 is {shipped}, below the required {args.min_recall_at_5}")


if __name__ == "__main__":
    main()
