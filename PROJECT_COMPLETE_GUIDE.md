# NEXUS AI (`AIDATABANK`) — Complete Project Guide

> **What this file is:** A complete, easy-to-understand guide to **everything** in our project — what it does, who uses it, how the **Frontend, Backend, DSA Engine, and Database** work together, and what every folder and file is for.

---

## 1. What Is This Project?

**NEXUS AI (`AIDATABANK`)** is an **AI Model Registry & Comparison Platform**.  
Think of it like **GSMArena or IMDb, but for AI models** (like ChatGPT/GPT, Claude, Gemini, Llama, DeepSeek, Mistral, Qwen, Grok, and Cohere).

Instead of visiting 9 different AI company websites to check prices, context limits, coding scores, or bug reports, NEXUS AI puts **100 AI models** into one clean, searchable dashboard backed by a **17-table relational database (DBMS)** and **custom Data Structures & Algorithms (DSA)**.

---

## 2. Who Will Use It? (Target Users & Use Cases)

| User Type | Why They Use NEXUS AI |
| :--- | :--- |
| **Software Developers & Startups** | Compare API pricing (input/output cost per 1M tokens) in their local currency (USD, PKR, EUR, etc.), check rate limits, and pick the cheapest model that supports tool calling or JSON output. |
| **AI / ML Engineers & Researchers** | Check real benchmark scores (SWE-bench Verified coding scores, Chatbot Arena Elo, MMLU, HumanEval, GPQA) and compare models side-by-side. |
| **Product Managers & Businesses** | Use the **Use-Case Matcher** to find the best AI model for a specific job (like Customer Support or Financial Analysis) within a set budget. |
| **Community Users** | Read or submit **1–5 star reviews** and report bugs (hallucinations, timeouts, formatting errors). |
| **Platform Admins** | Moderate user reviews (approve/reject), update bug report statuses (`open` → `resolved`), and monitor database/cache health. |

---

## 3. How the Whole System Works (4 Layers)

Our project is organized into **4 clean layers**:

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. FRONTEND (Streamlit UI) — frontend/app_ui.py + frontend/styles.py    │
│    7 interactive pages, dark "Ink + Acid Lime" theme, charts & tables   │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ calls
┌───────────────────────────────▼─────────────────────────────────────────┐
│ 2. BACKEND & API — backend/data_layer.py + backend/api.py (FastAPI)     │
│    Business logic, live currency converter, REST endpoints (/docs)      │
└──────────────┬───────────────────────────────────────────┬──────────────┘
               │ uses                                      │ queries
┌──────────────▼──────────────────┐         ┌──────────────▼──────────────┐
│ 3. DSA ENGINE — dsa/ +          │         │ 4. DATABASE (DBMS) — db/    │
│    backend/services/dsa_manager │         │    MySQL 8 (Aiven Cloud) +  │
│    Trie, HashTable, Stack,      │         │    SQLite local fallback    │
│    Queue, Heaps, Merge/QuickSort│         │    17 Tables, 6 Views,      │
│    Binary/Fuzzy Search          │         │    3 Triggers, 5 Procedures │
└─────────────────────────────────┘         └─────────────────────────────┘
```

### Step-by-Step: What Happens When a User Opens the App?
1. User runs `streamlit run app.py` (which launches `frontend/app_ui.py`).
2. `db/connection.py` connects to **Aiven Cloud MySQL 8** over SSL. (If offline, it automatically switches to `db/ai_registry.db` SQLite).
3. `backend/services/dsa_manager.py` loads the 100 models into an in-memory **Trie** (for instant autocomplete) and a **sorted list** (for binary search).
4. `backend/data_layer.py` fetches **live currency rates** from `https://open.er-api.com/v6/latest/USD` (cached for 1 hour).
5. The user browses, searches, filters, compares, or submits a review/bug report — and everything updates live!

---

## 4. Detailed Breakdown of Every Layer

### Layer 1: Frontend (`frontend/` & `app.py`)
- **`app.py` (Root entry point):** Thin launcher that runs `frontend/app_ui.py` (used by `streamlit run app.py` and Streamlit Cloud).
- **`frontend/styles.py`:** Custom dark **"Ink + Acid Lime"** design system, CSS styling, country flag formatters, and Altair chart theme.
- **`frontend/app_ui.py`:** The main web app with **7 pages**:
  1. **Frontier Model Directory (`page_directory`):** Search bar with live **Trie autocomplete pills**, quick preset filters (`All`, `Cheapest`, `Largest Context`, `Best Rated`, `Tool Calling`, `Reasoning`), multi-filter sidebar, **Merge Sort / Quick Sort** selector, and Table/Card view.
  2. **Compare Models (`page_compare`):** Side-by-side comparison of 2–4 models across pricing, context window, capabilities, and benchmark radar/bar charts.
  3. **Leaderboard (`page_leaderboard`):** Top rankings across 5 tabs: Score, Cost, Context, Rating, and All Metrics.
  4. **Model Profile (`page_profile`):** Deep dive into any single model across 6 tabs: Overview, Pricing, Benchmarks, Use Cases, Reviews, and Incidents.
  5. **Use-Case Matcher (`page_matcher`):** Pick a job (Coding, Finance, Customer Support, etc.), set max budget & minimum context, and get ranked recommendations.
  6. **Reviews & Incidents (`page_reviews`):** View bug/incident ledger, read community reviews, and submit new reviews or error reports.
  7. **Analytics (`page_analytics`):** System-wide charts, provider statistics, benchmark matrix, and live DB/DSA diagnostics.

---

### Layer 2: Backend & REST API (`backend/` & `main.py`)
The backend serves **both** the Streamlit UI (via `backend/data_layer.py`) and external/frontend clients (via **FastAPI** in `backend/api.py`):

- **`main.py`:** Exposes `app` from `backend/api.py` so you can run `uvicorn main:app --reload --port 8000` and open Swagger docs at `http://localhost:8000/docs`.
- **`backend/data_layer.py`:** The main bridge between the UI, Database, and DSA Engine. Also fetches live currency exchange rates from `open.er-api.com` (166 currencies, 1-hour cache).
- **`backend/currencies.py`:** Offline backup dictionary of currency symbols and fallback rates.
- **`backend/api.py` & `backend/routes/` (7 API Route Modules):**
  - `models.py` (`/api/models`): List, search, Trie autocomplete, Top-K (`Heap`), price-range (`Binary Search`), get by ID, add, delete.
  - `providers.py` (`/api/providers`): List, get details, full 3-part provider report (`sp_provider_report`), create, update, delete.
  - `benchmarks.py` (`/api/benchmarks`): List benchmarks, summary view, leaderboard, model scores, add score.
  - `compare.py` (`/api/compare`): Multi-model comparison, recommendation engine (`sp_recommend_model`), and stored-procedure compare (`sp_compare_models`).
  - `reviews.py` (`/api/reviews`): Get/post reviews, FIFO moderation queue (`next`, `peek`, `approve`, `reject`), get/post/update error reports.
  - `search.py` (`/api/search`): Advanced search, filter **Undo Stack**, search history **LinkedList**, recently viewed **CircularQueue**, and **DoublyLinkedList** back/forward browsing.
  - `admin.py` (`/api/admin`): System stats, cache stats/clear, rebuild DSA indexes, and academic summaries (`/dsa-summary`, `/dbms-summary`).
- **`backend/services/backend_service.py`:** Helper service layer connecting routes with `dsa_manager`.

---

### Layer 3: Custom DSA Engine (`dsa/` & `backend/services/dsa_manager.py`)
Every Data Structure and Algorithm in `dsa/` is **written from scratch in pure Python** (no shortcuts) and actively used in the app:

| File in `dsa/` | Data Structure / Algorithm | Where It Is Used in Our Project |
| :--- | :--- | :--- |
| `trie.py` | **Trie (Prefix Tree)** | Instant model-name autocomplete suggestions as you type. |
| `hash_table.py` | **Separate-Chaining Hash Table** | Caches frequent DB query results in memory with TTL (5 min) for fast repeat loads. |
| `stack.py` | **Stack (LIFO)** | **Filter Undo** — lets users undo their last applied search filters. |
| `queue_ds.py` | **Queue (FIFO)** | **Review Moderation Queue** — admins review pending user reviews in first-come-first-served order. |
| `circular_queue.py` | **Circular Queue (Ring Buffer)** | **Recently Viewed Models** — keeps the last 10 viewed models without growing forever. |
| `doubly_linked_list.py` | **Doubly Linked List** | **Browsing History** — supports Back / Forward navigation between model profiles. |
| `linked_list.py` | **Singly Linked List** | Stores chronological **Search Query History** per session. |
| `priority_queue.py` | **Min-Heap & Max-Heap** | **Top-K Extraction** (`top_k`) — quickly pulls top N cheapest, highest-rated, or largest-context models. |
| `sorting.py` | **Merge Sort & Quick Sort** | Sorts model directory results (`O(n log n)`) — user can even switch algorithms in the UI. |
| `searching.py` | **Binary Search, Linear & Fuzzy Search** | `binary_search_range` for fast price-range filtering; `fuzzy_search` for typo-tolerant search. |

---

### Layer 4: Database (`db/`)
*(See [DATABASE_ARCHITECTURE_GUIDE.md](file:///D:/dbms%20proejcct/DATABASE_ARCHITECTURE_GUIDE.md) for the full table-by-table breakdown.)*

- **`db/connection.py`:** Connects to **MySQL 8.x on Aiven Cloud** (using `.env` / Streamlit Secrets + `ca.pem` SSL), with automatic fallback to **`db/ai_registry.db` (SQLite)** if offline.
- **`db/sql/schema.sql`:** Creates all **17 normalized (3NF) tables** (`providers`, `model_families`, `model_versions`, `pricing_history`, `api_endpoints`, `capabilities`, `model_capabilities`, `benchmarks`, `benchmark_scores`, `use_cases`, `model_use_cases`, `tags`, `model_tags`, `user_reviews`, `error_reports`, `comparison_logs`, `search_logs`).
- **`db/sql/views.sql`:** **6 SQL Views** (`v_model_full_details`, `v_top_rated_models`, `v_free_models`, `v_model_benchmark_summary`, `v_provider_statistics`, `v_model_comparison_ready`).
- **`db/sql/triggers.sql`:** **3 Triggers** (block negative prices, clean/validate review ratings, auto-stamp `resolved_at` when bugs are resolved).
- **`db/sql/procedures.sql`:** **5 Stored Procedures** (`sp_search_models`, `sp_compare_models`, `sp_get_top_models`, `sp_recommend_model`, `sp_provider_report`).
- **`db/sql/indexes.sql`:** **16 Indexes** (15 B-Tree + 1 `FULLTEXT` index).
- **`db/seed.py` & `db/model_catalog.json`:** Populates all 17 tables with 100 models, 9 providers, 10 benchmarks, capabilities, reviews, and error reports.
- **`db/sync_benchmarks.py`:** Fetches **real live scores** from **SWE-bench Verified** (6 matched models) and **LMArena Chatbot Arena Elo** (14 matched models) and updates both MySQL and SQLite.

---

## 5. Other Important Project Files

| File | Purpose |
| :--- | :--- |
| `config.py` | Loads DB credentials, SQLite path, and DSA settings from `.env` or Streamlit Secrets. |
| `.env` / `ca.pem` | Private database credentials and Aiven SSL certificate (not pushed to GitHub). |
| `.streamlit/config.toml` | Streamlit Cloud & theme configuration (`headless = true`). |
| `requirements.txt` | Clean Python dependencies list (`streamlit`, `fastapi`, `uvicorn`, `mysql-connector-python`, `pandas`, `altair`, `requests`, etc.). |
| `test_data.py` | 11-step automated verification suite testing pricing, filters, comparison, leaderboard, recommendations, analytics, and schema counts. |
| `test_api.py` | Automated tests for FastAPI endpoints. |
| `run.bat` / `run_frontend.bat` | One-click Windows batch launchers for starting the backend, frontend, or seeding the DB. |

---

## 6. How to Run the Project Locally

1. **Run the Streamlit Web App:**
   ```powershell
   .\venv\Scripts\streamlit.exe run app.py
   ```
2. **Run the FastAPI REST Backend (Optional / API Mode):**
   ```powershell
   .\venv\Scripts\uvicorn.exe main:app --reload --port 8000
   ```
   Then open `http://localhost:8000/docs` for interactive Swagger API docs.
3. **Sync Latest Real Benchmark Scores:**
   ```powershell
   .\venv\Scripts\python.exe db\sync_benchmarks.py
   ```
4. **Run Data Layer Tests:**
   ```powershell
   .\venv\Scripts\python.exe test_data.py
   ```
