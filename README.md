# FactMesh

FactMesh pulls facts out of PDFs, ties each one to the exact place it came from, and shows where documents agree, disagree, or only seem to disagree.

[Watch the demo video](https://youtu.be/leD2jIQZTmk)

## Why

Company filings repeat the same figures in different words, units and periods. A language model can compare them, but it can also invent a quote. FactMesh checks every quote against the page before using it.

## How it works

```mermaid
flowchart LR
    A[PDF] --> B[Read page by page]
    B --> C[Model extracts facts]
    C --> D{Is the quote<br/>on the page?}
    D -- no --> E[Flag for review]
    D -- yes --> F[Save with page<br/>and position]
    F --> G[Find similar facts in<br/>other documents]
    G --> H[Model compares<br/>each pair]
    H --> I[Agrees, contradicts,<br/>or explained by context]
```

- **Quotes are checked in code, not by the model.** A quote that isn't on the page is flagged, its confidence drops to 0.30, and it is never compared with other facts.
- **New documents don't trigger a full recheck.** Each new fact is compared with at most five similar facts from other documents.
- **Facts keep their extra details.** Currency, region or accounting standard go into a JSON column, so new kinds of facts need no schema change.
- **A failed model call is an error.** Keyword rules never stand in for a model you configured.

## Run it

You need Python 3.10 or later.

```bash
git clone https://github.com/22AmitDeo/FactMesh.git
cd FactMesh
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # add a Groq or Gemini key
uvicorn app.main:app --port 9000
```

Open http://localhost:9000, or http://localhost:9000/docs for the API. Run the tests with `python -m pytest`; they need no key.

**Without a key**, simple keyword rules replace the model. They exist for the tests and for a quick look at the interface. They miss most facts in real filings.

## Try it on real filings

[starter-datasets](starter-datasets) has public filings from Delhivery and reports on the Indian economy. This command reads six pages of the Delhivery filings and writes every match it finds, right or wrong, to `examples/RESULTS.md`:

```bash
python -m examples.run_real
```

## Limits

- Tables are read as plain text, so a number can lose its row or column heading.
- Words like "it" or "this segment" are not linked back to what they refer to.
- A sentence that continues on the next page is cut in two.
- Similar facts are found by scanning every stored fact in memory, which won't suit very large collections.
- There is no login. Run it on your own computer only.

## Built with

FastAPI, SQLite, PyMuPDF, Sentence-Transformers, Groq (Llama) or Google Gemini, and plain HTML, CSS and JavaScript.
