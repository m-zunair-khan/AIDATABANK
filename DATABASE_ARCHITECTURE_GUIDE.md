# AI Model Registry (`AIDATABANK`) — Simple Database Guide

This guide explains how our database works in **simple, everyday language** so you can easily understand it and explain it to your professors and external examiners.

---

## 1. The Big Picture (How to Explain It in 30 Seconds)

> *"Our project is an **AI Model Registry** — like an IMDb or GSMArena for AI models (GPT, Claude, Gemini, Llama, DeepSeek, Grok, etc.).  
> It runs on **MySQL 8 (on Aiven Cloud)** as the main database, and automatically switches to a local **SQLite file (`db/ai_registry.db`)** if the cloud or internet goes down.  
> It has **19 connected tables** (17 core catalog/analytics tables + 2 user/session auth tables) that store **209 AI models**, AI companies, prices, **live official benchmark scores**, capabilities, user reviews, bug reports, user accounts, and activity logs."*

---

## 2. Where Did All the Data Come From?

Think of our data as coming from **3 places**:

### Place 1: Fetched Live from Official APIs & Public Feeds
1. **Live Model Catalog (`db/sync_models.py` → OpenRouter API):**
   - Connects to `https://openrouter.ai/api/v1/models` and imports real models from our **9 AI providers** (skipping duplicates by checking both `external_id` and model name).
   - Automatically fills `model_versions`, `pricing_history`, `api_endpoints`, `model_capabilities` (including `Image Gen`, `Vision`, `Tool Calling`, `Reasoning`), and `model_use_cases`.
   - Brought our catalog from the original 100 seeded models up to **209 models** (including **10 image-generation models**).
   - Admins can also trigger this anytime with one click (**Sync New Models (OpenRouter API)** in the Admin Panel).

2. **Real Benchmark Scores (`db/sync_benchmarks.py` — 377 Live Official Scores):**
   Our sync script pulls real verified scores from **4 official public sources** and batch-updates both MySQL and SQLite:
   - **SWE-bench Verified** (GitHub `leaderboards.json`) → **28 models**
   - **LMArena / Chatbot Arena Elo** (GitHub `scores.json`) → **31 models**
   - **EvalPlus** (GitHub `results.json`) → **HumanEval** (**12 models**)
   - **Epoch AI (`epoch.ai/data/benchmark_data.zip`)** → **GPQA Diamond** (**92**), **AIME 2024** (**91**), **ARC-AGI** (**72**), **MATH** (**25**), **MMLU** (**20**), **GSM8K** (**6**)
   - *(Plus **100** official scores for **LiveCodeBench**.)*
   - *Why aren't all 209 models 100% matched?* Some models in the catalog are newer, specialized (like image/audio), or baseline/sample entries that don't appear on every public leaderboard yet. Our script only writes exact verified matches and keeps baseline values for the rest so it never invents fake official scores.

3. **Live Currency Rates (`open.er-api.com`):**
   - Inside the database, all prices are **always saved in USD**.
   - When a user picks PKR, EUR, GBP, etc. in the top-right **Billing Currency** dropdown, the backend fetches **live exchange rates** (166 currencies, cached for 1 hour) and converts prices on screen. If offline, it uses a built-in backup currency table.

### Place 2: Loaded Once by Our Seeder Script (`db/seed.py`)
When setting up the database from scratch, `db/seed.py` fills the core tables:
1. Reads **`db/model_catalog.json`** (the initial **100 AI models**) into `model_families`, `model_versions`, `pricing_history`, and `api_endpoints`.
2. Inserts **9 AI companies** (`providers`), **9 capabilities** (`capabilities`), **10 benchmarks** (`benchmarks`), **7 use cases** (`use_cases`, including `Image Generation & Visual Creation`), and **7 tags** (`tags`).
3. Connects each model to its capabilities, use cases, and tags.
4. Seeds baseline benchmark scores, **122+ sample user reviews**, and **23 sample bug reports** so the app is ready to use right away.

### Place 3: Added Live by Users & Admins Inside the App
- **Accounts & Login Sessions (`users`, `user_sessions`):** Users can sign up freely, update their email, change their password, and stay signed in for **30 days** across browser refreshes (`?sid=` token).
- **User Reviews (`user_reviews`):** Logged-in users rate a model (1–5 stars) and write a review. New reviews wait in a moderation queue for an admin to approve.
- **Bug / Error Reports (`error_reports`):** Logged-in users report issues like hallucinations or timeouts.
- **Admin Actions:** Admins can add new models, **archive (soft delete)** or **restore** models (`status = 'discontinued'`), permanently delete models, approve/reject reviews, and resolve bug reports.
- **Automatic Activity Logs:** Every search (`search_logs`) and model comparison (`comparison_logs`) is recorded automatically for the Admin Activity Analytics tab.

---

## 3. All 19 Tables — Explained Simply

You can group all 19 tables into **5 easy buckets**:

```
[1. Who Makes the Model] ──► [2. Specs, Price & API] ──► [3. Skills, Tests & Tags] ──► [4. Reviews & Logs] ──► [5. Auth & Sessions]
```

### Bucket 1: Who Makes the Model? (3 Tables)
1. **`providers` (9 rows)** — The AI companies (Alibaba Qwen, Anthropic, Cohere, DeepSeek, Google, Meta, Mistral AI, OpenAI, xAI), their country, and founding year.
2. **`model_families` (11 rows)** — Product lines under each company (e.g., OpenAI has `GPT` and `o-series`; Google has `Gemini` and `Gemma`).
   - *Link:* One provider has **many** families (`1:N`).
3. **`model_versions` (209 rows)** — **The main center table.** Every specific model release (`Claude Opus 4.5`, `Llama 3.3 70B`, `o3`, etc.), its context size, `input_modalities`, `output_modalities`, and `status` (`active` or `discontinued` for soft delete).
   - *Link:* One family has **many** versions (`1:N`). A version can also point to an older `parent_version_id` (self-link).

### Bucket 2: Price & API Details (2 Tables)
4. **`pricing_history` (209+ rows)** — Input & output price per 1 million tokens (in USD), along with the date the price started.
   - *Why a separate table?* So if a model's price changes later, we keep old prices as history instead of overwriting them (`1:N`).
5. **`api_endpoints` (209 rows)** — The API URL, auth type (`api_key`, `oauth`, `none`), docs link, and rate limit for each model.
   - *Link:* **1-to-1 (`1:1`)** — each model version has one unique API endpoint row.

### Bucket 3: Skills, Benchmarks, Use Cases & Tags (8 Tables)
These use **4 "master list" tables** + **4 "bridge (junction)" tables** for **Many-to-Many (`M:N`)** relationships:

| Master List Table | Bridge (Junction) Table | What It Connects |
| :--- | :--- | :--- |
| 6. **`capabilities`** (9 rows) | 7. **`model_capabilities`** | Connects models ↔ skills (Vision, Coding, Reasoning, Tool Calling, etc.) + proficiency (`basic`, `good`, `excellent`). |
| 8. **`benchmarks`** (10 rows) | 9. **`benchmark_scores`** | Connects models ↔ tests (MMLU, HumanEval, GSM8K, MATH, Arena Elo, GPQA Diamond, SWE-bench, LiveCodeBench, AIME 2024, ARC-AGI) + score, date & source (`Official` vs `Seeded`). |
| 10. **`use_cases`** (7 rows) | 11. **`model_use_cases`** | Connects models ↔ jobs (Coding, Customer Support, Finance, Image Generation & Visual Creation, etc.) + suitability score (`0.00`–`1.00`). |
| 12. **`tags`** (7 rows) | 13. **`model_tags`** | Connects models ↔ UI badges (`Open-Source`, `Frontier`, `Budget-Friendly`, etc.). |

### Bucket 4: User Feedback & Logs (4 Tables)
14. **`user_reviews` (122+ rows)** — Star ratings (`1–5`) and comments written by users, plus an `is_approved` flag for admin moderation.
15. **`error_reports` (23+ rows)** — Bug reports (`hallucination`, `timeout`, `refusal`, etc.), severity (`low` to `critical`), and status (`open` → `resolved`).
16. **`comparison_logs`** — Saves which two models a user compared and which one won.
17. **`search_logs`** — Saves what users searched for and what filters they used (stored as `JSON` in MySQL).

### Bucket 5: User Accounts & Persistent Sessions (2 Tables)
18. **`users`** — Stores registered accounts (`user_id`, unique `username`, optional unique `email`, salted PBKDF2-HMAC-SHA256 `password_hash`, and `role`: `'user'` or `'admin'`). Default admin (`admin`) is seeded automatically.
19. **`user_sessions`** — Stores SHA-256 hashed session tokens (`token_hash`, `user_id`, `expires_at` = 30 days) so logged-in users stay signed in when they refresh the browser.

---

## 4. How the Database Works Behind the Scenes

### 1. Automatic MySQL + SQLite Backup (`db/connection.py`)
- Normally, the app talks to **MySQL 8 on Aiven Cloud** (secure SSL connection via `ca.pem`).
- If the cloud DB is unreachable, it **automatically switches to `db/ai_registry.db` (SQLite)** so the app never crashes.
- Both `sync_models.py`, `sync_benchmarks.py`, and `backend/auth.py` keep SQLite synced whenever MySQL is active.

### 2. Soft Delete (`status = 'discontinued'`)
- Instead of permanently erasing a model right away, admins can **Archive** a model. That sets `status = 'discontinued'` on `model_versions` so it disappears from public catalog pages while keeping all historical reviews, prices, and logs intact — and it can be **Restored** anytime.

### 3. 6 Views (Saved Shortcuts) — `db/sql/views.sql`
- **`v_model_full_details`**: Combines model + family + provider + latest price into one clean view.
- **`v_top_rated_models`**: Calculates average star rating from approved reviews.
- **`v_free_models`**: Shows only free models.
- **`v_model_benchmark_summary`**: Shows benchmark scores side-by-side for each model.
- **`v_provider_statistics`**: Shows total models, free models, and average price per company.
- **`v_model_comparison_ready`**: Bundles specs, price, rating, skills, and scores for Compare.

### 4. 3 Triggers (Automatic Rules) — `db/sql/triggers.sql`
- **`trg_validate_pricing`**: Blocks negative prices before inserting into `pricing_history`.
- **`trg_review_rating_check`**: Trims extra spaces from `reviewer_name` and validates rating `1–5`.
- **`trg_error_resolve_timestamp`**: Automatically stamps `resolved_at = NOW()` when an admin marks a bug as `resolved` or `wont_fix`.

### 5. 5 Stored Procedures (Reusable Actions) — `db/sql/procedures.sql`
- **`sp_search_models`**: Searches models by name, free-only, context size, max price, and capability.
- **`sp_compare_models`**: Compares 2 models side-by-side and logs the comparison.
- **`sp_get_top_models`**: Returns top N models by rating, cheapest price, biggest context, or newest date.
- **`sp_recommend_model`**: Recommends the best models for a specific use case within budget (with automatic Python/SQLite emulation if a cloud MySQL instance doesn't have the procedure loaded).
- **`sp_provider_report`**: Builds a full 3-part report for any AI company.

### 6. 16 Indexes (Speed Boosters) — `db/sql/indexes.sql`
- **15 B-Tree indexes** on IDs, dates, statuses, and ratings so filtering and joins stay fast.
- **1 `FULLTEXT` index** on model names and descriptions for fast text search.

---

## 5. Easy Answers for Common Viva Questions

- **Q: Why do you need a database if you are using APIs?**  
  **A:** *"APIs only give separate pieces of raw data (OpenRouter gives model specs/pricing, Epoch AI gives GPQA/MMLU/MATH/AIME/ARC-AGI, EvalPlus gives HumanEval, SWE-bench and LMArena give coding/voting scores, and open.er-api gives exchange rates). Our database combines everything into one normalized place, keeps price history, links models to capabilities and use cases, stores user accounts, reviews, and bug reports, and still works offline via SQLite."*

- **Q: How did you avoid duplicate data (Normalization / 3NF)?**  
  **A:** *"We don't repeat company details or family names inside all 209 model rows. Companies live in `providers`, families in `model_families`, and releases in `model_versions` linked by foreign keys. Many-to-many data like capabilities, tags, use cases, and benchmarks use junction tables."*

- **Q: What happens if you delete a company from `providers`?**  
  **A:** *"Our foreign keys use `ON DELETE CASCADE`, so deleting a provider automatically cleans up its families, models, prices, benchmarks, and reviews — leaving no orphan rows. Only `comparison_logs.winner_version_id` uses `ON DELETE SET NULL` so past comparison logs aren't lost."*
