# NEXUS AI (`AIDATABANK`) — Complete Project Guide

> **What this file is:** A complete, easy-to-understand guide to **everything** in our project — what it does, who uses it, how the **Frontend, Backend, Auth, DSA Engine, and Database** work together, and what every folder and file does.

---

## 1. What Is This Project?

**NEXUS AI (`AIDATABANK`)** is an **AI Model Registry, Cost Estimator & Comparison Platform**.  
Think of it like **GSMArena or IMDb, but for AI models** (GPT, Claude, Gemini, Llama, DeepSeek, Mistral, Qwen, Grok, and Cohere).

Instead of visiting 9 different AI company websites to check prices, context limits, coding/math scores, or bug reports, NEXUS AI puts **209 AI models** into one clean, searchable web app backed by a **19-table relational database (DBMS)**, **live official APIs**, **role-based authentication**, and **custom Data Structures & Algorithms (DSA)**.

---

## 2. Who Will Use It? (Users & Permissions)

| Role | What They Can Do |
| :--- | :--- |
| **Guests (No Sign-In Needed)** | Browse all **209 models**, filter by lab/capabilities (including **Image Gen**), compare 2–4 models, check Leaderboards, use the **Cost Calculator** & **Cost Matcher**, and view Analytics. |
| **Signed-In Users** | Everything Guests can do, **plus**: submit **1–5 star reviews**, report **bugs/incidents**, **export CSV / JSON** reports, and manage their **Profile & Password** (staying signed in for 30 days across browser refreshes). |
| **Platform Admins** | Everything Users can do, **plus**: access the **Admin Panel** to approve/reject reviews, triage bug reports (`open` → `resolved`), sync new models from **OpenRouter** and live scores from **4 official benchmark feeds**, archive/restore models, and view user & search analytics. |

---

## 3. How the Whole System Works (4 Layers)

Our project is organized into **4 clean layers**:

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. FRONTEND (Streamlit UI) — frontend/app_ui.py + frontend/styles.py    │
│    11 pages (Models, Compare, Leaderboard, Cost Calculator, Matcher,    │
│    Reviews, Analytics, Sign In/Up, My Profile, Admin Panel)             │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ calls
┌───────────────────────────────▼─────────────────────────────────────────┐
│ 2. BACKEND, AUTH & API — backend/data_layer.py + backend/auth.py +      │
│    backend/api.py (FastAPI)                                             │
│    Cost math, live 166-currency FX, PBKDF2 login + 30-day sessions      │
└──────────────┬───────────────────────────────────────────┬──────────────┘
               │ uses                                      │ queries
┌──────────────▼──────────────────┐         ┌──────────────▼──────────────┐
│ 3. DSA ENGINE — dsa/ +          │         │ 4. DATABASE (DBMS) — db/    │
│    backend/services/dsa_manager │         │    MySQL 8 (Aiven Cloud) +  │
│    Trie, HashTable, Stack,      │         │    SQLite local fallback    │
│    Queue, Heaps, Merge/QuickSort│         │    19 Tables, 6 Views,      │
│    Binary/Fuzzy Search          │         │    3 Triggers, 5 Procedures │
└─────────────────────────────────┘         └─────────────────────────────┘
```

### Step-by-Step: What Happens When Someone Opens the App?
1. The app starts via `app.py`, which launches `frontend/app_ui.py`.
2. `db/connection.py` connects to **Aiven Cloud MySQL 8** over SSL. (If offline, it automatically switches to `db/ai_registry.db` SQLite).
3. If the user already has a `?sid=` session token in the URL, `backend/auth.py` checks `user_sessions` and keeps them signed in automatically across browser refreshes.
4. `backend/services/dsa_manager.py` loads the **209 models** into an in-memory **Trie** (instant autocomplete) and a **sorted list** (fast range/binary search).
5. `backend/data_layer.py` fetches **live currency rates** from `https://open.er-api.com/v6/latest/USD` (166 currencies, cached for 1 hour).
6. All database prices stay in USD and convert dynamically to whichever **Billing Currency** the user selects in the top-right dropdown.

---

## 4. Detailed Breakdown of Every Layer

### Layer 1: Frontend (`frontend/` & `app.py`)
- **`app.py`:** Thin launcher that runs `frontend/app_ui.py` (used by `streamlit run app.py` and Streamlit Cloud).
- **`frontend/styles.py`:** Custom dark **"Ink + Acid Lime"** design system, CSS table/badge styling, country flag formatters, and Altair chart theme (with `labelLimit=350` so long model names never get cut off).
- **`frontend/app_ui.py`:** The main web app with **11 pages**:
  1. **Models (`page_directory`):** Search bar with instant autocomplete pills, preset buttons (`All`, `Cheapest`, `Largest context`, `Best rated`, `Tool calling`, `Reasoning`, `Image Gen`), multi-filters (`AI Lab`, `Capabilities`, `Max Price`, `Min Context`), **Sort dropdown** + clean HTML table with ▲▼ sort indicators, Table / Cards view, and **Undo Filter**.
  2. **Compare (`page_compare`):** Side-by-side comparison of 2–4 models across pricing, context window, capabilities, and benchmark charts.
  3. **Leaderboard (`page_leaderboard`):** Top rankings across 5 tabs: Score, Cost, Context, Rating, and All Metrics.
  4. **Profile (`page_profile`):** Deep dive into any single model across 6 tabs: Overview, Pricing, Benchmarks, Use Cases, Reviews, and Incidents.
  5. **Cost Calculator (`page_calculator`):** Enter expected **Daily Requests**, **Avg Input Tokens**, and **Avg Output Tokens** to calculate Monthly & Yearly costs across all 209 models (with provider/free filters, bar chart, and login-gated CSV/JSON export) in your selected top-right **Billing Currency**.
  6. **Cost Matcher (`page_matcher`):** Pick a job (Coding, Finance, Image Generation & Visual Creation, Customer Support, etc.), set max budget & minimum context, and get ranked model recommendations.
  7. **Audit & Incidents (`page_reviews`):** View bug/incident reports and community reviews (guests can browse; signed-in users can submit new reviews or bug reports).
  8. **Analytics (`page_analytics`):** System-wide charts, saved report presets, provider statistics, and benchmark matrix.
  9. **Sign In / Account (`page_account`):** Switch between Guest Mode, Sign In, or Create Free Account.
  10. **My Profile (`page_profile_settings`, logged-in users only):** Update your email, change your password, and view your submitted reviews and bug reports.
  11. **Admin Panel (`page_admin`, admins only):** 5 tabs:
      - *Pending Reviews* (approve or reject user reviews)
      - *Incident Triage* (update bug statuses)
      - *Catalog & Benchmark Sync* (**Run Live Benchmark Sync Now**, **Sync New Models (OpenRouter API)**, Official vs Seeded status table, Add Model, Archive/Restore/Delete models)
      - *Users & Diagnostics* (clear cache, rebuild search index, view users & table counts)
      - *Activity Analytics* (top search keywords, daily search volume, most-compared model pairs)

---

### Layer 2: Backend, Auth & REST API (`backend/` & `main.py`)
- **`backend/data_layer.py`:** Central business-logic layer connecting the UI, Database, and DSA Engine. Handles model filtering (`image_gen_only`, price caps, capabilities), **Cost Calculator** math (`calculate_model_costs`), leaderboards, recommendations, and live currency conversion (`open.er-api.com`).
- **`backend/auth.py`:** Full authentication & admin module:
  - Salted **PBKDF2-HMAC-SHA256** password hashing (120,000 iterations).
  - Persistent **30-day session tokens** stored in `user_sessions` (SHA-256 hashed) so page refreshes don't log you out.
  - Profile email/password updates, user activity history, soft-delete (`archive_model_admin` / `restore_model_admin`), benchmark sync status, and search/comparison analytics.
  - Keeps local SQLite synced automatically whenever MySQL is active.
- **`backend/currencies.py`:** Offline backup dictionary of currency symbols and fallback rates.
- **`main.py` & `backend/api.py` & `backend/routes/` (7 FastAPI Route Modules):**
  Optional REST API (`uvicorn main:app --reload --port 8000` → Swagger UI at `/docs`):
  - `models.py` (`/api/models`), `providers.py` (`/api/providers`), `benchmarks.py` (`/api/benchmarks`), `compare.py` (`/api/compare`), `reviews.py` (`/api/reviews`), `search.py` (`/api/search`), `admin.py` (`/api/admin`).
- **`backend/services/backend_service.py`:** Helper SQL service layer connecting routes and `data_layer.py` with `dsa_manager`.

---

### Layer 3: Custom DSA Engine (`dsa/` & `backend/services/dsa_manager.py`)
Every Data Structure and Algorithm in `dsa/` is **written from scratch in pure Python** and used inside the app:

| File in `dsa/` | Data Structure / Algorithm | Where It Is Used |
| :--- | :--- | :--- |
| `trie.py` | **Trie (Prefix Tree)** | Instant model-name autocomplete suggestions as you type. |
| `hash_table.py` | **Separate-Chaining Hash Table** | Caches frequent DB query results in memory (5-min TTL) for fast repeat loads. |
| `stack.py` | **Stack (LIFO)** | **Undo Filter** — lets users undo their last applied filter change. |
| `queue_ds.py` | **Queue (FIFO)** | **Review Moderation Queue** — processes pending reviews in first-come-first-served order. |
| `circular_queue.py` | **Circular Queue (Ring Buffer)** | **Recently Viewed Models** — stores the last 10 viewed models in fixed memory. |
| `doubly_linked_list.py` | **Doubly Linked List** | **Browsing History** — Back / Forward navigation between model profiles. |
| `linked_list.py` | **Singly Linked List** | Stores chronological **Search Query History** per session. |
| `priority_queue.py` | **Min-Heap & Max-Heap** | **Top-K Extraction** — quickly pulls top N cheapest, highest-rated, or largest-context models. |
| `sorting.py` | **Merge Sort & Quick Sort** | Sorts catalog results (`O(n log n)`). |
| `searching.py` | **Binary Search, Linear & Fuzzy Search** | `binary_search_range` for fast price-range filtering; `fuzzy_search` for typo-tolerant search. |

---

### Layer 4: Database & Live Sync (`db/`)
*(See [DATABASE_ARCHITECTURE_GUIDE.md](file:///D:/dbms%20proejcct/DATABASE_ARCHITECTURE_GUIDE.md) for the full table-by-table breakdown.)*

- **`db/connection.py`:** Connects to **MySQL 8.x on Aiven Cloud** (with SSL `ca.pem`), automatically falling back to **`db/ai_registry.db` (SQLite)** if offline.
- **`db/sql/`:**
  - `schema.sql` — 17 core 3NF tables (plus `users` and `user_sessions` created by `backend/auth.py` = **19 tables total**).
  - `views.sql` — 6 SQL Views.
  - `triggers.sql` — 3 Triggers.
  - `procedures.sql` — 5 Stored Procedures.
  - `indexes.sql` — 16 Indexes (15 B-Tree + 1 `FULLTEXT`).
- **`db/seed.py` & `db/model_catalog.json`:** Initial database seeder (100 models, 9 providers, 10 benchmarks, reviews, incidents).
- **`db/sync_models.py`:** Connects to the **OpenRouter API** (`https://openrouter.ai/api/v1/models`) to import new models from our 9 providers without duplicates (bringing the catalog to **209 models** including **10 image-generation models**), updates both MySQL and SQLite, and rebuilds DSA indexes.
- **`db/sync_benchmarks.py`:** Pulls **377 live official benchmark scores** from:
  - **SWE-bench Verified** (GitHub `leaderboards.json`)
  - **LMArena / Chatbot Arena Elo** (GitHub `scores.json`)
  - **EvalPlus** (GitHub `results.json` → **HumanEval**)
  - **Epoch AI** (`benchmark_data.zip` → **GPQA Diamond**, **AIME 2024**, **ARC-AGI**, **MATH**, **MMLU**, **GSM8K**)

---

## 5. Other Important Project Files

| File | Purpose |
| :--- | :--- |
| `config.py` | Loads DB credentials, SQLite path, and DSA settings from `.env` or Streamlit Secrets. |
| `.env` / `ca.pem` | Private database credentials and Aiven SSL certificate (not pushed to GitHub). |
| `.streamlit/config.toml` | Streamlit Cloud & theme configuration (`headless = true`). |
| `requirements.txt` | Python dependencies (`streamlit`, `fastapi`, `uvicorn`, `mysql-connector-python`, `pandas`, `altair`, `requests`, etc.). |
| `test_data.py` | 11-step automated test suite verifying pricing, filters, comparison, leaderboard, recommendations, analytics, and schema counts. |
| `test_api.py` | Automated tests for FastAPI endpoints. |
| `run.bat` / `run_frontend.bat` | One-click Windows batch launchers for starting the app or backend. |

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
   Then open `http://localhost:8000/docs` for Swagger API docs.
3. **Sync New Models from OpenRouter API:**
   ```powershell
   .\venv\Scripts\python.exe db\sync_models.py
   ```
4. **Sync Latest Official Benchmark Scores:**
   ```powershell
   .\venv\Scripts\python.exe db\sync_benchmarks.py
   ```
5. **Run Data Layer Tests:**
   ```powershell
   .\venv\Scripts\python.exe test_data.py
   ```
