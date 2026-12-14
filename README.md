# DocuMind
Enterprise Retrieval-Augmented Document Intelligence Assistant

DocuMind is a single-user, local-first extractive document assistant. It ranks lexical matches and quotes source text. No LLM, model download, embedding service, API key, GPU, training or external database is involved. The interface bundles fonts and scripts locally. Network access is needed to install dependencies.

## Run locally

Use Python 3.12 and Node 22+ with npm. Run commands from the DocuMind folder. On Windows run **start.bat** and open http://127.0.0.1:8765. The launcher builds the client and serves it with FastAPI. Close with Ctrl+C. After changing Python requirements reinstall them with .venv\Scripts\python.exe -m pip install -r backend\requirements.txt.

On macOS or Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
(cd frontend && npm ci && npm run build)
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8765
```

For later restarts from DocuMind:

```sh
cd backend
../.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765 or see http://127.0.0.1:8765/docs for interactive REST documentation. For development leave FastAPI running and run **cd frontend** then **npm run dev -- --host 127.0.0.1** in a second terminal. Vite proxies /api from http://127.0.0.1:5173. Rebuild for changes to appear on port 8765.

## Five-minute demonstration

1. On first launch, five fictional four-page Northstar PDFs are generated, stored and processed with the same parsers as uploads. Choose “How many annual leave days are available?” and click the inline citation to see the 24-day rule on page 1.
2. Ask “Which page mentions this?” and then try “What is the capital of Norway?” Select only Internship Guidelines and ask “Which document mentions the submission deadline?” Compare BM25, TF-IDF and Combined in the composer.
3. Drop a PDF and DOCX into the workspace. Use Document library to inspect metadata, notes and chunks. Click a filename to preview. PDF pages are rendered locally as images. Use Find to inspect highlighted text separately. Word, Markdown, CSV and UTF-8 plain text are displayed as text.
4. Expand **Workspace tools**. Select Employee Leave Policy and Internship Guidelines. In Compare enter “eligibility requirements”. Each column is independently retrieved. Save or download your findings. Collections are many-to-many. The checkboxes are the working document selection.
5. Run Evaluation. Open the question details to inspect expected and retrieved pages. System monitor polls every 2.5 seconds. Settings offers application data export (SQLite SQL dump and original files) and a separate source archive without runtime data.

## Implementation

- React, Vite, Tailwind, Inter, Lucide and Recharts. FastAPI and SQLite use local data/mind.db and UUID-named files under data/uploads. Set DOCUMIND_DATA to an absolute directory before startup to change storage.
- ingestion.py uses PyMuPDF, python-docx and UTF-8 decoding. The default chunker aims for 300 words with 50 overlapping words. Fixed, paragraph and sentence modes respect page or section boundaries. Character offsets are zero-based, end-exclusive, relative to the extracted page or block. Line references are one-based. Change settings then rebuild to re-chunk existing files.
- retrieval.py caches one selected corpus in memory. The selection, display names and latest chunk IDs determine reuse. Subsets are filtered before scoring. BM25 uses rank-bm25 BM25Plus with delta zero. TF-IDF uses normalized sparse dot products. Combined adds 1/(60 + rank) per positive ranking. Exact phrase filters normalized substrings. The optional minimum cosine gate applies to all modes. Scores have different scales and do not measure factual confidence.
- answers.py uses word overlap, contiguous sentence spans, duplicate suppression and a minimum match heuristic. memory.py handles simple references and document ordinals in library order. citations.py persists the source snapshot. Answers refer to one-based positions in hits. Replace the AnswerProvider in main.py to change generation. interfaces.py contains future adapters for encoders, vector stores, chunking, transformations, reranking, workflows, speech and queues. No optional model services are installed.
- Summaries select sentences nearest the TF-IDF centroid in source order. Key points and important sentences are length presets. Comparisons show shared vocabulary, unique terms, pairwise cosine and per-file evidence. Pattern extraction can misclassify values. psutil reports host utilization. PDF reports use ReportLab standard fonts and have limited Unicode coverage.
- Evaluation uses regenerated fictional PDFs isolated from personal uploads. Each of 20 answerable questions has one labeled page. Four unrelated questions test rejection. Precision@K divides a page hit by K. Recall and hit rate coincide with one relevant page. MRR averages reciprocal first matching rank with zero for a miss. Rejection accuracy counts insufficient-evidence responses on unrelated questions. Evaluation timings exclude index construction, network and rendering. Dashboard timings include retrieval preparation and exclude persistence and client rendering. The 90% retrieval and five-second answer targets are goals. This small, author-written benchmark shares wording with its sources and does not grade answer correctness.

## Privacy and limitations

Use on a trusted machine. A hosted preview stores uploads on its host. Run locally for private documents. There is no authentication, user isolation or encryption at rest. Do not expose the backend publicly. Deleting a file removes it from retrieval and removes the local original. Existing conversation snapshots, logs, exports and saved reports can retain text. Disabling chat history affects future turns. Search history is independent. Back up data before removing it. Demo reset replaces demo documents and their associated notes and memberships.

No OCR, visual PDF annotation, general reasoning, semantic search, legal interpretation or contradiction detection. Scans need prior OCR. Extraction depends on source reading order and may miss complex tables, headers or images. Heuristics can miss paraphrases or select irrelevant text. Review quoted context. Large indexes, reports, and ZIP exports use memory. Upload progress tracks files, not bytes. Use modest local corpora. Settings default to 40 MB per file. CSV is treated as text.

## Tests

From DocuMind with the virtual environment activated, run **python -m pytest -q tests**. Tests use temporary data and create a 105-page PDF and Word table. The separate frontend check is **cd frontend && npm run build**.
