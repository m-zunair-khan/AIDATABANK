# AI Model Registry (`AIDATABANK`) — Simple Database Guide

This guide explains how our database works in **simple, everyday language** so you can easily explain it to your professors and external examiners.

---

## 1. The Big Picture (How to Explain It in 30 Seconds)

> *"Our project is an **AI Model Registry** — like an IMDb or comparison site for AI models (GPT, Claude, Gemini, Llama, DeepSeek, etc.).  
> It runs on **MySQL 8 (on Aiven Cloud)** as the main database, and automatically switches to a local **SQLite file** if the internet or cloud goes down.  
> It has **17 connected tables** that store AI companies, model versions, prices, real benchmark scores, capabilities, user reviews, bug reports, and search logs."*

---

## 2. Where Did All the Data Come From?

Think of our data as coming from **3 places**:

### Place 1: Fetched Live from Real APIs / Public Feeds
1. **Real Benchmark Scores (`db/sync_benchmarks.py`)**:
   - **SWE-bench Verified** (coding benchmark): Our script downloads the official JSON leaderboard from GitHub and updates **6 real models** in our database (for example: `Claude Opus 4.5` = `79.2%`, `DeepSeek V3.2` = `70.0%`, `o3` = `58.4%`).
   - **LMArena / Chatbot Arena Elo** (human voting leaderboard): Our script downloads the official Elo scores JSON and updates **14 real models** (for example: `o3` = `1409.3`, `Llama 4 Maverick` = `1394.3`, `Gemma 3 27B` = `1339.0`).
   - *Why only 6 and 14 out of 100?* Because some models in our catalog are future/sample names (like `GPT-6` or `Claude 5`) that don't exist on real leaderboards yet. Our script only updates exact real matches so it never puts fake or wrong numbers on a model.
2. **Live Currency Rates (`open.er-api.com`)**:
   - Inside the database, all prices are saved in **USD**.
   - When a user picks PKR, EUR, GBP, etc. in the app, the backend fetches **live exchange rates** (for 166 currencies, cached for 1 hour) and converts the USD price on the screen. If offline, it uses a backup currency table.

### Place 2: Loaded Once by Our Seeder Script (`db/seed.py`)
When we set up the database from scratch, `db/seed.py` fills all 17 tables in **10 simple steps**:
1. Reads **`db/model_catalog.json`** (which has **100 AI models** with their names, IDs like `openai/o3`, context length, prices, and features) and inserts them into `model_families`, `model_versions`, `pricing_history`, and `api_endpoints`.
2. Inserts the **9 AI companies** (`providers`), **9 capabilities** (`capabilities`), **10 benchmarks** (`benchmarks`), **6 use cases** (`use_cases`), and **7 tags** (`tags`).
3. Connects each model to its capabilities, use cases, and tags.
4. Generates baseline scores for all 10 benchmarks (`100 models × 10 = 1,000 rows`) — and then `sync_benchmarks.py` replaces the matched ones with real API scores.
5. Adds **123 sample user reviews** (some approved, some waiting for admin approval) and **23 sample bug reports** so the app already looks realistic when opened.

### Place 3: Added Manually / By Users Inside the App
Whenever someone uses the website/app, new rows are added live:
- **User Reviews (`user_reviews`):** Users rate a model (1 to 5 stars) and write a review. New reviews wait for an admin to approve them.
- **Bug / Error Reports (`error_reports`):** Users report issues like hallucinations or timeouts.
- **Admin Actions:** Admins can add new models, approve reviews, or mark bug reports as resolved.
- **Automatic Activity Logs:** Every time someone searches (`search_logs`) or compares two models (`comparison_logs`), the database quietly records it.

---

## 3. All 17 Tables — Explained Simply

You can group all 17 tables into **4 easy buckets**:

```
[1. Who Makes the Model] ──► [2. Specs, Price & API] ──► [3. Skills, Tests & Tags] ──► [4. Users & Logs]
```

### Bucket 1: Who Makes the Model? (3 Tables)
1. **`providers` (9 rows)** — The AI companies (OpenAI, Anthropic, Google, Meta, etc.), their country, and founding year.
2. **`model_families` (11 rows)** — The product lines under each company (e.g., OpenAI has `GPT` and `o-series`; Google has `Gemini` and `Gemma`).
   - *Link:* One provider has **many** families (`1:N`).
3. **`model_versions` (100 rows)** — **The main center table.** Every specific model release (`Claude Opus 4.5`, `Llama 3.3 70B`, `o3`), its context size, and features.
   - *Link:* One family has **many** versions (`1:N`). A version can also point to an older `parent_version_id` (self-link).

### Bucket 2: Price & API Details (2 Tables)
4. **`pricing_history` (100 rows)** — Input & output price per 1 million tokens, along with the date the price started.
   - *Why a separate table?* So if a model's price drops next month, we keep the old price for history instead of erasing it (`1:N`).
5. **`api_endpoints` (100 rows)** — The API URL, login type (`api_key`, `oauth`, `none`), docs link, and rate limit for each model.
   - *Link:* **1-to-1 (`1:1`)** — each model version has one unique API endpoint row.

### Bucket 3: Skills, Benchmarks, Use Cases & Tags (8 Tables)
These use **4 "master list" tables** + **4 "bridge (junction)" tables** for **Many-to-Many (`M:N`)** relationships (because one model can have many skills, and one skill belongs to many models):

| Master List Table | Bridge (Junction) Table | What It Connects |
| :--- | :--- | :--- |
| 6. **`capabilities`** (9 rows) | 7. **`model_capabilities`** (542 rows) | Connects models ↔ skills (Vision, Coding, Reasoning) + proficiency (`basic`, `good`, `excellent`). |
| 8. **`benchmarks`** (10 rows) | 9. **`benchmark_scores`** (1,000 rows) | Connects models ↔ tests (MMLU, HumanEval, SWE-bench, Arena Elo) + exact score & source. |
| 10. **`use_cases`** (6 rows) | 11. **`model_use_cases`** (352 rows) | Connects models ↔ jobs (Coding, Customer Support, Finance) + suitability score (`0.00` to `1.00`). |
| 12. **`tags`** (7 rows) | 13. **`model_tags`** (275 rows) | Connects models ↔ UI badges (`Open-Source`, `Frontier`, `Budget-Friendly`). |

### Bucket 4: User Feedback & Logs (4 Tables)
14. **`user_reviews` (123 rows)** — Star ratings (`1–5`) and comments written by users, plus an `is_approved` flag for moderation.
15. **`error_reports` (23 rows)** — Bug reports (`hallucination`, `timeout`, `refusal`, etc.), severity (`low` to `critical`), and status (`open` → `resolved`).
16. **`comparison_logs` (0+ rows)** — Saves which two models a user compared and which one won.
17. **`search_logs` (10+ rows)** — Saves what users searched for and what filters they used (stored as `JSON` in MySQL).

---

## 4. How the Database Works Behind the Scenes

### 1. Automatic MySQL + SQLite Backup (`db/connection.py`)
- Normally, the app talks to **MySQL 8 on Aiven Cloud** (secure SSL connection).
- If the cloud DB is unreachable, it **automatically switches to `db/ai_registry.db` (SQLite)** on your laptop so the app still works 100%.
- When `sync_benchmarks.py` runs, it updates **both** MySQL and SQLite so they stay in sync.

### 2. 6 Views (Saved Shortcuts) — `db/sql/views.sql`
Instead of writing huge `JOIN` queries again and again, we saved 6 ready-made views:
- **`v_model_full_details`**: Combines model + family + provider + latest price into one clean view.
- **`v_top_rated_models`**: Calculates average star rating from approved reviews.
- **`v_free_models`**: Shows only free models.
- **`v_model_benchmark_summary`**: Shows all benchmark categories side-by-side for each model.
- **`v_provider_statistics`**: Shows total models, free models, and average price per company.
- **`v_model_comparison_ready`**: Bundles specs, price, rating, skills, and scores for the Compare page.

### 3. 3 Triggers (Automatic Rules) — `db/sql/triggers.sql`
Triggers run automatically before data is saved:
- **`trg_validate_pricing`**: Blocks negative prices before inserting into `pricing_history`.
- **`trg_review_rating_check`**: Trims extra spaces from `reviewer_name` and checks rating is `1–5`.
- **`trg_error_resolve_timestamp`**: Automatically fills `resolved_at = NOW()` when an admin marks a bug as `resolved` or `wont_fix`.

### 4. 5 Stored Procedures (Reusable Actions) — `db/sql/procedures.sql`
- **`sp_search_models`**: Searches models by name, free-only, context size, max price, and capability.
- **`sp_compare_models`**: Compares 2 models side-by-side and logs the comparison.
- **`sp_get_top_models`**: Returns top N models by rating, cheapest price, biggest context, or newest date.
- **`sp_recommend_model`**: Recommends the best models for a specific use case within a user's budget.
- **`sp_provider_report`**: Builds a full 3-part report for any AI company.

### 5. 16 Indexes (Speed Boosters) — `db/sql/indexes.sql`
- **15 B-Tree indexes** on IDs, dates, statuses, and ratings so filtering and joins stay fast.
- **1 `FULLTEXT` index** on model names and descriptions for fast text search.

---

## 5. Easy Answers for Common Viva Questions

- **Q: Why do you need a database if you are using APIs?**  
  **A:** *"APIs only give raw, separate pieces of data (one API gives exchange rates, another gives SWE-bench scores, another gives Arena Elo). Our database combines everything into one organized place, keeps price history, links models to capabilities and use cases, stores user reviews and bug reports, and still works offline."*

- **Q: How did you avoid duplicate data (Normalization / 3NF)?**  
  **A:** *"We didn't repeat company details or family names inside all 100 model rows. Instead, companies are in `providers`, families are in `model_families`, and models are in `model_versions` linked by foreign keys. Many-to-many data like skills, tags, and benchmarks use junction tables."*

- **Q: What happens if you delete a company from `providers`?**  
  **A:** *"Because our foreign keys use `ON DELETE CASCADE`, deleting a provider automatically cleans up its families, models, prices, benchmarks, and reviews — so no broken/orphan rows are left behind. Only `comparison_logs.winner_version_id` uses `ON DELETE SET NULL` so old comparison history isn't lost."*
