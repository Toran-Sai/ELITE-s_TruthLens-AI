# TruthLens AI

**Live Demo: ** [https://elite-struthlens-ai-bwj8fszodbpa4ztu6g6s98.streamlit.app/]([https://your-app-name.streamlit.app](https://elite-struthlens-ai-bwj8fszodbpa4ztu6g6s98.streamlit.app/))

A post-hoc fact-checking and claim auditing dashboard for LLM-generated text. TruthLens decomposes multi-sentence passages into atomic claims, pulls live evidence from Wikipedia and web search in parallel, evaluates math expressions safely via Python's `ast` module, and routes low-confidence items for human review.

![TruthLens AI Science & Geography Audit](assets/science-audit/1_1.png)

## Why I Built It

LLMs routinely mix accurate facts with subtle hallucinations—like rounding errors, swapped entities, or confident-sounding math mistakes—in the same paragraph. Instead of relying on static vector databases or slow sequential scraping, I built TruthLens as a three-stage async pipeline:

1. **Claim Decomposition (`truthlens/verifier.py`)**: Uses `gemini-3.1-flash-lite` with Pydantic structured outputs to isolate atomic claims, extract canonical Wikipedia entity titles, generate neutral search queries, and pull out explicit arithmetic expressions.
2. **Concurrent Evidence Retrieval (`truthlens/retriever.py`)**: Queries Wikipedia's REST Summary API, Wikipedia's full-text Search API, DuckDuckGo (`ddgs`), and any user-cited URLs concurrently via `asyncio` and `httpx` (throttled with `asyncio.Semaphore` and guarded against private-IP SSRF in `truthlens/security.py`).
3. **Batch NLI & AST Audit (`truthlens/verifier.py` & `truthlens/security.py`)**: Computes arithmetic expressions deterministically via Python's `ast` module (never `eval()`), then runs a single batched Natural Language Inference (NLI) pass across all retrieved snippets to assign verdicts (`SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`), confidence scores, and grounded corrections.

## Dashboard Features & Controls

* **Bring-Your-Own-Key (BYOK) Session Auth**: Visitors enter their own Gemini API key in the sidebar password field (`type="password"`). Keys are held strictly in temporary session memory for the current run and never written to disk or logged.
* **Built-In Sample Scenarios**: One-click preset loader in the sidebar covering science/planetary benchmarks, quantitative math traps, and live URL citation checks, paired with a **Clear** button to reset the workspace.
* **KPI Summary Strip**: Displays **Total Claims**, **Supported**, **Contradicted**, **Review Queue** count, and end-to-end **Runtime (s)** at the top of every audit.
* **Interactive Verdict & Confidence Filters**:
  * **Show Verdicts**: Multi-select filter to isolate `SUPPORTED`, `CONTRADICTED`, or `INSUFFICIENT_EVIDENCE` claims.
  * **Minimum Confidence (%)**: Slider (`0%–100%`) to hide low-certainty results or focus on high-confidence verdicts.
  * **Human Review Queue Only**: Checkbox filter that narrows the main view strictly to flagged claims (`INSUFFICIENT_EVIDENCE` or confidence `< 70%`).
* **Three-Tab Audit Workspace**:
  * **Claim-by-Claim Audit**: Cards displaying claim IDs (`C001`, `C002`, ...), verdict badges, confidence scores, model reasoning, red **Grounded Correction** callouts for contradicted claims, and expandable **Evidence & Source Citations** with source stance tags (`[SUPPORTED]`, `[CONTRADICTED]`, `[NEUTRAL]`) and verbatim quotes.
  * **Human Review Queue**: Dedicated tab isolating claims that fell below the 70% confidence threshold or lacked sufficient evidence.
  * **Raw JSON Report**: Full structured audit payload with a one-click **Download Audit Report (JSON)** button (`truthlens_audit_report.json`).
* **Security Hardening**:
  * **AST Math Sandbox**: Parses arithmetic with `ast.parse(..., mode="eval")` and allows only basic numeric operators, blocking arbitrary code execution.
  * **SSRF & Domain Authority Checks**: Resolves hostnames before fetching user-cited URLs to block `localhost` and private IP ranges (`ip.is_global`), while prioritizing trusted domains (`.gov`, `.edu`, `.int`, `wikipedia.org`, `nist.gov`, `nasa.gov`, etc.).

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
├── app.py                  # Streamlit dashboard, BYOK sidebar & filters
├── test_runner.py          # CLI benchmark script
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template for CLI runs
├── assets/                 # Dark-mode CSS & benchmark screenshots
├── tests/                  # Pytest suite for AST math & SSRF guards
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

2. **Start the Streamlit UI**
   ```bash
   streamlit run app.py
   ```
   Paste your Gemini API key into the **Gemini API Key** sidebar input and click **▶ Run Verification**.

3. **Run the CLI benchmark (optional)**
   ```bash
   cp .env.example .env
   # Open .env and set GEMINI_API_KEY=your_key_here
   python test_runner.py
   ```

4. **Run unit tests**
   ```bash
   pytest
   ```

## Current Limitations

- **Paywalled & Bot-Blocked Sites**: Cited URLs behind paywalls or strict bot protection return empty excerpts and fall back to web search snippets.
- **Multi-Hop Claims**: Claims that require combining facts across 3+ separate pages can occasionally fall into `INSUFFICIENT_EVIDENCE` and route to the human review queue.
- **Rate Limits**: Heavy concurrent runs may briefly throttle free DuckDuckGo search endpoints, falling back to Wikipedia's REST and Search APIs.
