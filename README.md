# AI Knowledge Assistant

Ask questions about your PDF, DOCX and TXT files in Arabic or English. Answers stream from Claude and cite the page and, for regulations, the article (المادة) they came from.

**[Run the whole assistant in Colab](https://colab.research.google.com/github/Aalezz/rag-knowledge-assistant/blob/main/colab.ipynb)**. It starts the real backend with a free local model, so you need no API key.

**Stack:** FastAPI · Claude · hybrid search (BM25 + ChromaDB) · Redis · React · Docker · Prometheus metrics · GitHub Actions

## Saudi Labor Law assistant

**[Open it](https://aalezz.github.io/demos/labor-law/)**. Ask in everyday Arabic ("فصلوني بدون سبب", "كيف ينحسب الأوفرتايم؟") or simple English and get the article that answers, word for word, with its number. It also calculates the end-of-service award. It runs in the browser from the 249 articles published by the [Ministry of Human Resources](https://www.hrsd.gov.sa/knowledge-centre/decisions-and-regulations/regulation-and-procedures/%D9%86%D8%B8%D8%A7%D9%85-%D8%A7%D9%84%D8%B9%D9%85%D9%84), and says so when a question is outside the law. It quotes the law and writes no answer of its own; the full application below adds written answers.

| Correct article, on 77 test questions | First result | In the top 3 |
|---|---|---|
| Ordinary Arabic search | 49% | 65% |
| **Assistant, first run** | **81%** | **94%** |
| Assistant now, after adding the words those questions showed to be missing | 96% | 99% |

The first run is the fair number, because the last row was improved with the same questions. 41 questions were written for this project and kept aside during development, 22 follow the topics and article references of the Ministry of Justice's guide to labour courts, and 14 are from the Ministry of Human Resources' guide. None come from real users. Run it yourself with `node demo/eval/run.mjs`.

What makes the difference: a lexicon that maps everyday words to the law's words, a short heading for each article, and holding back the rules for sailors, miners, minors and women unless the question is about them.

## Results of the search step on a larger set

Retrieval on **10,414 Arabic questions** over **5,731 passages** of Saudi regulations, from [ArabLegalEval](https://github.com/Thiqah/ArabLegalEval):

| Lexical search | Recall@1 | Recall@5 | MRR@10 |
|---|---|---|---|
| Split on spaces | 69.7% | 84.4% | 0.762 |
| + Arabic normalisation | 76.9% | 90.7% | 0.829 |
| **+ light stemming (used here)** | **78.3%** | **92.2%** | **0.845** |

Handling Arabic properly halves the share of questions whose passage is missing from the top five, from 15.6% to 7.8%.

**How to read this.** The questions were generated from the passages and reuse their wording, which helps lexical search. Use the table to compare methods, not as accuracy on real users' questions. Not measured yet: dense and hybrid search on this data, and the quality of the generated answers. To measure the first two:

```bash
cd backend && pip install -r requirements-dense.txt
python -m evals.run_retrieval --dense intfloat/multilingual-e5-small
```

CI repeats the lexical evaluation on every pull request and fails if Recall@5 falls below 91.5%.

## How it works

```
upload ─► extract text ─► split by article ─► SQLite ─┬─► BM25 (Arabic-aware)
                                                      └─► ChromaDB (multilingual-e5-small)

question ─► history from Redis ─► rewrite follow-ups ─► search both ─► fuse rankings
                                                                           │
             tokens, then cited sources ◄─ check citations ◄─ Claude ◄─────┘
```

- **Memory.** Earlier turns are read from Redis, sent to Claude and used to rewrite follow-up questions before searching. History survives a restart.
- **Streaming.** Each token is forwarded as Claude produces it.
- **Grounding.** Only sources the answer cites are shown. A cited number that matches no source is returned in `invalid_citations` and counted in the metrics. If nothing matches, the model is not called.
- **Cache.** Uploading or deleting a document invalidates earlier answers. Answers that depended on a conversation are never reused in another one.
- **Operations.** JSON logs, `/health`, and `/metrics` with time to first token, retrieval time, tokens and invalid citations. Upload size limit and optional API key.

## Run it

```bash
cp .env.example .env      # add your ANTHROPIC_API_KEY
docker compose up --build
```

Open http://localhost:3000. The API docs are at http://localhost:8000/docs. The first start downloads the embedding model.

**Free, with a local model.** The backend also works with [Ollama](https://ollama.com/download), which answers the same API calls as Claude. Install it, run `ollama pull gemma3:12b`, and use the three lines marked in `.env.example`. Answers are weaker than Claude's.

Without Docker, with Redis on port 6379:

```bash
cd backend && pip install -r requirements-dense.txt
ANTHROPIC_API_KEY=... uvicorn app.main:create_app --factory

cd frontend && npm install && npm run dev
```

Set `EMBEDDING_MODEL=` (empty) for lexical search only, with no model download.

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest
```

The tests use a real Redis and ChromaDB, and run the Anthropic SDK against a local server, so they need no API key.

## Limits

- Scanned documents are rejected with a message; there is no OCR yet.
- Everyone who can reach the API searches the same documents. There are no user accounts.
- The BM25 index lives in memory, so run one backend process.

## Author

Alezz Aldumaini · [Portfolio](https://aalezz.github.io) · [alezz.aldumaini@gmail.com](mailto:alezz.aldumaini@gmail.com)
