"""Run FactMesh on real pages of the Delhivery filings and write what it found.

    python -m examples.run_real

Needs GROQ_API_KEY or GEMINI_API_KEY. Every quote in examples/RESULTS.md comes from
this run. Nothing is typed in by hand, and wrong answers are kept.
"""

import asyncio
import logging
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "starter-datasets" / "delhivery"
OUTPUT = ROOT / "examples" / "RESULTS.md"

# PDF page numbers, chosen because these pages report overlapping FY24 figures.
PAGES = {
    "02-delhivery-annual-report-fy24-excerpt.pdf": {4, 34, 36},
    "03-delhivery-q4-fy24-earnings-presentation.pdf": {6, 7, 9},
}


class ErrorCounter(logging.Handler):
    """Counts pipeline errors, because a failed page otherwise just yields no facts."""

    def __init__(self):
        super().__init__(level=logging.ERROR)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


def cell(text) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def render(relations, flagged, fact_count, model) -> str:
    lines = [
        "# Results on real documents",
        "",
        f"Written by `python -m examples.run_real` on {date.today().isoformat()} with `{model}`. "
        "The verdicts are the model's own and have not been corrected.",
        "",
        "Pages read: " + "; ".join(f"`{name}` {sorted(pages)}" for name, pages in PAGES.items()) + ".",
        "",
        f"{fact_count} facts, {len(relations)} relationships, {len(flagged)} quotes flagged as not in the source.",
    ]
    for kind in ("corroborates", "contradicts", "reconciled"):
        matching = [r for r in relations if r.type == kind]
        lines += ["", f"## {kind.capitalize()} ({len(matching)})"]
        for r in matching:
            lines += ["", "| Document | Page | Value | Period | Quote |", "|---|---|---|---|---|"]
            for f in (r.fact_a, r.fact_b):
                lines.append(
                    f"| {cell(f.document.filename)} | {f.page} | {cell(f.value)} | {cell(f.time_scope)} | {cell(f.quote)} |"
                )
            lines += ["", f"Reason given: {cell(r.explanation)}"]
    lines += ["", f"## Flagged quotes ({len(flagged)})", ""]
    lines += [f"- {cell(f.document.filename)}, page {f.page}: {cell(f.quote)}" for f in flagged]
    return "\n".join(lines).rstrip() + "\n"


async def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="factmesh-"))
    os.environ["DATABASE_URL"] = f"sqlite:///{(work / 'run.db').as_posix()}"

    from app.config import settings
    from app.models.database import FactModel, RelationModel
    from app.services.pipeline import IngestionPipeline
    from app.storage.db import SessionLocal, init_db

    if not (settings.GROQ_API_KEY or settings.GEMINI_API_KEY):
        print("Set GROQ_API_KEY or GEMINI_API_KEY in .env first.")
        return 1
    # One provider per run, so the results can name the model that made them.
    from app.services.llm_client import llm_client

    if llm_client.groq_client:
        llm_client.gemini_client = None
        model = settings.GROQ_MODEL
    elif llm_client.gemini_client:
        model = settings.GEMINI_MODEL
    else:
        print("The LLM client could not start. Check the key and the installed packages.")
        return 1

    errors = ErrorCounter()
    logging.getLogger("app").addHandler(errors)
    init_db()
    with SessionLocal() as db:
        for name, pages in PAGES.items():
            doc = await IngestionPipeline.process_document(db, DATA / name, filename=name, pages=pages)
            print(f"{name}: {doc.status}")
        if errors.messages:
            print(f"Stopped without writing results, {len(errors.messages)} errors. First: {errors.messages[0]}")
            return 1
        relations = db.query(RelationModel).all()
        flagged = db.query(FactModel).filter_by(is_hallucinated_quote=True).all()
        OUTPUT.write_text(render(relations, flagged, db.query(FactModel).count(), model), encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
