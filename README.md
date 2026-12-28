# TruthLens AI

**Live Demo: ** [https://elite-struthlens-ai-bwj8fszodbpa4ztu6g6s98.streamlit.app/]([https://your-app-name.streamlit.app](https://elite-struthlens-ai-bwj8fszodbpa4ztu6g6s98.streamlit.app/))

A post-hoc fact-checking and claim auditing tool for LLM-generated text. TruthLens breaks down multi-sentence responses into atomic claims, pulls live evidence from Wikipedia and web search concurrently, checks arithmetic expressions safely using Python's `ast` module, and flags low-confidence results for human review.

![TruthLens AI Science & Geography Audit](assets/science-audit/1_1.png)

## Why I Built It

LLMs routinely mix accurate facts with subtle hallucinations—like rounding errors, swapped entities, or confident-sounding math mistakes—in the same paragraph. Instead of relying on static vector databases or slow sequential scraping, I designed TruthLens as a lightweight, three-stage async pipeline:

1. **Claim Decomposition (`truthlens/verifier.py`)**: Uses `gemini-3.1-flash-lite` with Pydantic structured outputs to isolate atomic claims, extract canonical Wikipedia entity titles, generate neutral search queries, and pull out explicit math expressions.
2. **Concurrent Evidence Retrieval (`truthlens/retriever.py`)**: Queries Wikipedia's REST Summary API, Wikipedia's full-text Search API, DuckDuckGo (`ddgs`), and any user-cited URLs in parallel via `asyncio` and `httpx` (with private-IP/SSRF filtering in `truthlens/security.py`).
3. **Batch NLI & AST Audit (`truthlens/verifier.py` & `truthlens/security.py`)**: Evaluates arithmetic expressions deterministically via Python's `ast` module (avoiding `eval()`), then runs a single batched Natural Language Inference (NLI) pass over all retrieved snippets to assign verdicts (`SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`), confidence scores, and grounded corrections.

## Benchmark & Demo Runs

Moving from sequential HTML scraping + keyword heuristics to async API retrieval + batched NLI cut end-to-end runtime by more than half while eliminating false positives on negated myths and entity swaps:

| Scenario | Claims Audited | Supported | Contradicted | Runtime |
| :--- | :---: | :---: | :---: | :---: |
| **Earth & Planetary Facts** | 4 | 2 | 2 | 10.76s |
| **Constants, Myths & Elevation** | 3 | 2 | 1 | 10.65s |
| **Math & Quantitative Audit** | 3 | 2 | 1 | 12.78s |
| **URL Citation & History Check** | 2 | 1 | 1 | 11.27s |

### 1. Science & Geography Audit

**Earth & Planetary Facts (4 Claims — 10.76s)**
![Earth and Planetary Facts Overview](assets/science-audit/1_1.png)

<details>
<summary>View Claim-by-Claim Breakdown (C002 – C004)</summary>
<br>

![Earth and Planetary Facts Claims](assets/science-audit/1_2.png)
</details>

**Physical Constants, Debunked Myths & Elevation (3 Claims — 10.65s)**
![Constants and Myths Overview](assets/science-audit/2_1.png)

<details>
<summary>View Claim-by-Claim Breakdown (C001 – C003)</summary>
<br>

![Constants and Myths Claims](assets/science-audit/2_2.png)
</details>

### 2. Quantitative & Math Verification
Deterministic AST evaluation catches subtle calculation errors (like `3.14159 * 100 = 350.0`) alongside standard factual claims:

![Math and Quantitative Audit Overview](assets/math-audit/1.png)

<details>
<summary>View Claim-by-Claim Breakdown (C001 – C003)</summary>
<br>

![Math and Quantitative Audit Claims](assets/math-audit/2.png)
</details>

### 3. Citation & Historical Fact Checking
Validates public URLs safely and cross-checks cited claims against live sources:

![Citation and Historical Fact Check](assets/citation-audit/1.png)

## Project Structure

```text
truthLens-AI/
├── app.py                  # Streamlit dashboard entrypoint
├── test_runner.py          # CLI benchmark script
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── assets/                 # Dark-mode CSS & benchmark screenshots
├── tests/                  # Unit tests for AST math & SSRF guards
└── truthlens/
    ├── __init__.py
    ├── schemas.py          # Pydantic schemas & trusted domain list
    ├── security.py         # Safe AST math evaluator & SSRF IP check
    ├── retriever.py        # Async Wikipedia, DDGS & citation fetcher
    ├── verifier.py         # Claim extraction & batch NLI auditor
    └── ui.py               # Streamlit dark theme & card components
```

## Setup & Usage

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Add your Gemini API key**
   ```bash
   cp .env.example .env
   # Open .env and set GEMINI_API_KEY=your_key_here
   ```

3. **Run unit tests**
   ```bash
   pytest
   ```

4. **Run the CLI benchmark**
   ```bash
   python test_runner.py
   ```

5. **Start the Streamlit UI**
   ```bash
   streamlit run app.py
   ```

## Current Limitations

- **Paywalled & Bot-Blocked Sites**: Cited URLs behind paywalls or strict bot protection return empty excerpts and fall back to web search snippets.
- **Multi-Hop Claims**: Claims that require combining facts across 3+ separate pages can occasionally fall into `INSUFFICIENT_EVIDENCE` and route to the human review queue.
- **Rate Limits**: Heavy concurrent runs may briefly throttle free DuckDuckGo search endpoints, falling back to Wikipedia's REST and Search APIs.
