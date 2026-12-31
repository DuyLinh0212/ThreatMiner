# ThreatMiner — Cybersecurity Pattern Mining & Network Anomaly Detection

**ThreatMiner** is a full-stack cybersecurity analytics and intrusion pattern discovery platform built to mine interpretable **Association Rules (`IF ... THEN ...`)** from large-scale network traffic telemetry (**BCCC-CSE-CIC-IDS2018**), rigorously validate generalization on held-out test splits and **Stratified K-Fold Cross-Validation**, benchmark against supervised ML baselines (**Decision Tree** & **Random Forest**), and analyze unseen uploaded network flow CSVs without data leakage.

---

## Dashboard Preview

### 1. SOC Command Overview (`/`)
![SOC Command Overview](docs/screenshots/01-overview.png)

### 2. Dataset Explorer (`/datasets`) & Labels / Features Glossary (`/glossary`)
| Dataset Explorer & Polars Profiling | Labels & Features Threat Glossary |
| :---: | :---: |
| ![Dataset Explorer](docs/screenshots/02-dataset-explorer.png) | ![Labels & Features Glossary](docs/screenshots/03-labels-features-glossary.png) |

### 3. Transaction Builder & Association Rules Explorer (`/mining`)
| Leakage-Free Transaction Builder & FP-Growth Config | Association Rules Explorer & Support × Confidence Matrix |
| :---: | :---: |
| ![Transaction Builder & FP-Growth Config](docs/screenshots/04-mining-builder.png) | ![Association Rules Explorer](docs/screenshots/05-rules-explorer.png) |

### 4. Held-Out 30% Test Evaluation & Multi-Class Confusion Matrix (`/evaluation`)
![Evaluation Dashboard & Confusion Matrix](docs/screenshots/06-evaluation-confusion-matrix.png)

### 5. CSV Upload Threat Detection (`/detection`) & Audit Reports (`/reports`)
| Unseen CSV Schema Validation & Threat Detection | Unified Reports & CSV / JSON / PDF Exports |
| :---: | :---: |
| ![CSV Upload & Threat Detection](docs/screenshots/07-csv-detection.png) | ![Reports & Audit History](docs/screenshots/08-reports-history.png) |

---

## Key Capabilities

### Module 1 — Dataset Explorer, Threat Glossary, Transaction Builder & Association Rule Mining
- **Dataset Explorer (`/datasets`)**: Profiles `BCCC-CSE-CIC-IDS2018` via **Polars**, displaying record/feature counts, missing & infinite value ratios, traffic distribution across all 14 classes, Top 10 traffic classes, continuous feature histograms (`Flow Duration`, `Packet Rate`, `Flow Bytes/s`, `Mean Payload Size`, `Packet IAT Mean`, `Total Packets`), and AJAX-searchable feature statistics.
- **Labels & Features Glossary (`/glossary`)**: Interactive bilingual (VI/EN) SOC knowledge base explaining all **14 traffic labels** (e.g., `DoS_Golden_Eye`, `DoS_HULK`, `DoS_Slowloris`, `DDoS_HOIC`, `Bot`, `SQL_Injection`, `Infiltration`, `Benign`) with plain-language mechanisms, network telemetry signatures, common target ports, SOC mitigations, and live PostgreSQL record counts/shares — plus **15 core network features** with live min/median/max/distinct statistics and detection roles, powered by AJAX filtering (`GET /api/knowledge/glossary`).
- **Leakage-Free Transaction Builder (`/mining`)**:
  - Interactive selection of network telemetry features.
  - Configurable discretization (**Quantile**, **Equal Width**, plus **Semantic Service-Port Buckets** for `dst_port` preserving IANA service ports like `FTP21`, `SSH22`, `DNS53`, `HTTP80`, `HTTPS443`, `RDP3389`, `HTTP8080`).
  - **Strict No-Leakage Guarantee**: Train/Test split happens *before* discretization; thresholds are fitted strictly on the **70% Train split** and frozen into PostgreSQL `mining_models` for reuse on Test and uploaded CSVs.
- **High-Speed FP-Growth Pattern Mining (`/mining`)**:
  - **Python MLxtend FP-Growth (`Polars + NumPy`)** (`mlxtend.frequent_patterns.fpgrowth`) for fast in-memory mining (~9s per run) with zero JVM overhead.
  - **Class-Balanced Rare-Attack Mining**, **CBA Database Coverage Pruning**, **CMAR Weighted Multi-Rule Voting**, and **Two-Stage Hierarchical Mining** (`Benign Guard → 13 Attack Classes`).
  - Presets: **Conservative**, **Balanced**, **Exploratory**, and **Custom**.
- **Association Rules Explorer & Attack Comparison (`/mining`)**:
  - AJAX search/filter by attack class, network feature, attack-only toggle, live Support & Confidence sliders.
  - Quick sort shortcuts: **Highest Lift**, **Most Items**, **Highest Confidence**.
  - Interactive Support × Confidence × Lift scatter matrix, attack-group comparison chart/table, rule detail inspection modal, frozen threshold viewer, and **CSV / JSON / PDF** export.

### Module 2 — New Data Evaluation, Baselines & Stratified K-Fold CV (`/evaluation`)
- **Held-Out 30% Test Evaluation**: Transforms test flows using the model's frozen training thresholds **without `label` in the input transaction**.
- **Rule Conflict Resolution & 3-Way Verdict Separation**:
  - Configurable priority (`Confidence → Lift → Support`, `Lift → Confidence → Support`, or `Support → Confidence → Lift`).
  - Explicitly distinguishes **`Predicted Attack`**, **`No Alert` (Benign)**, and **`Uncovered`** (never silently defaulting uncovered flows to Benign).
- **Rich Diagnostics**: Accuracy, Attack Precision, Attack Recall, Attack F1, **Macro-F1**, False Positive Rate (FPR), Rule Coverage, interactive **Multi-Class Confusion Matrix Heatmap** (including `Uncovered` column), per-class metrics table, and cross-model benchmark table.
- **Supervised ML Baselines**: Trains **Decision Tree** and **Random Forest** (`scikit-learn`) on the exact same 70/30 split and feature set for transparent comparison.
- **Stratified K-Fold Cross-Validation**: Leakage-free K-Fold validation (`K = 3, 5, 10`) that re-fits discretization thresholds and re-mines rules independently inside every fold, reporting **`Mean ± Std`** across folds to quantify generalization stability.

### Module 3 — CSV Upload, Schema Validation & Threat Detection (`/detection`)
- **Strict Pre-Flight Schema Validation**: Checks file format (`.csv`), required model columns, numeric/categorical type mismatches, null/NaN/Infinity counts, and extra unsupported columns — halts safely with clear diagnostics if incompatible.
- **Frozen Pipeline Reuse**: Applies the exact discretization thresholds saved in the selected Mining Model without re-fitting on uploaded CSV data.
- **Unlabeled Inference Integrity**: When an uploaded CSV contains no ground-truth `label` column, the UI clearly runs in Unlabeled Inference Mode and intentionally omits Accuracy/Precision metrics.
- **SOC Flow Forensic Inspection**: Filter flows via AJAX by Verdict, Attack Class, Triggered Rule, or Search; click any flow to inspect full metadata, conflict-resolved triggered rules (Support/Confidence/Lift), highlighted matching discretized items, and raw feature values.
- **Real Unseen Test CSV Downloads**: Built-in 1-click download of unlabeled or labeled sample CSVs sampled directly from each model's held-out 30% test split.

### Module 4 — Reports & Audit History (`/reports`)
- Unified searchable and category-filterable history of Mining Models, Test Evaluations, and CSV Detection runs with 1-click **CSV**, **JSON**, and **ReportLab PDF** export.

---

## System Architecture

```mermaid
flowchart TD
    UI["Presentation Layer<br/>Next.js 15 · React 19 · TypeScript · Tailwind CSS · Recharts · Custom SVGs"]
    API["Application Layer<br/>FastAPI REST API · Schema Validation · Conflict Resolution · ReportLab PDF"]
    PROC["Processing Layer<br/>Polars 2.2 · Pandas · NumPy · MLxtend FP-Growth · Scikit-learn"]
    DB["Storage Layer<br/>PostgreSQL 18 (8 Tables) · Local Parquet Dataset & Train/Test Splits · Upload/Export Storage"]

    UI <-->|"AJAX REST JSON / Multipart CSV"| API
    API <--> PROC
    API <--> DB
    PROC <--> DB
```

### Tech Stack
| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS 4, Recharts | Responsive dark cybersecurity SOC dashboard (7 pages, VI/EN bilingual sync, custom SVG icons) |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2, ReportLab | REST API, CSV validation, rule matching orchestration, CSV/JSON/PDF report generation |
| **Data & Mining** | Polars 2.2, Pandas, NumPy, MLxtend, Scikit-learn | Parquet ETL, fast profiling, discretization, FP-Growth, CBA/CMAR, Stratified K-Fold CV, Hybrid SOC ML fallback, ML baselines |
| **Database & Storage** | PostgreSQL 18, SQLAlchemy 2, Psycopg 3, Apache Parquet | Persistent metadata, versioned models, frozen thresholds, rules, evaluations, K-Fold runs, detections |

---

## Dataset — BCCC-CSE-CIC-IDS2018

Sourced directly from HuggingFace [`init5iv3/BCCC-CSE-CIC-IDS2018`](https://huggingface.co/datasets/init5iv3/BCCC-CSE-CIC-IDS2018) (`12` Parquet shards, `48.18M` total rows, `323` raw NTLFlowLyzer columns). ThreatMiner's ingestion script (`backend/scripts/download_dataset.py`) scans all 12 shards via remote Parquet columnar projection and builds a multi-class local Parquet dataset (`192,148` flows, `53` curated network features) preserving all **14 traffic classes**:

`Benign` · `Bot` · `DoS_HULK` · `DoS_SlowHTTP` · `DoS_Golden_Eye` · `DoS_Slowloris` · `DDoS_LOIC_HTTP` · `DDoS_HOIC` · `Brute_Force_SSH` · `Brute_Force_FTP` · `Brute_Force_Web` · `Brute_Force_XSS` · `SQL_Injection` · `Infiltration`

---

## Experimental Results (Real Data — BCCC-CSE-CIC-IDS2018)

### 1. Held-Out 30% Test Split Comparison (`57,645` Unseen Flows)

| Model / Method | Engine & Enhancements | Rules | Mining Time | Accuracy | Attack F1 | Macro-F1 (14 cls) | FPR | Coverage |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **FP-Growth (Python) — Cân bằng lớp hiếm** | Class-Balanced FP-Growth (3-bin Quantile) | 694 | 10.8 s | 78.51% | 84.42% | 53.68% | 4.82% | 83.31% |
| **FP-Growth (Python) — Tách Port dịch vụ** | Class-Balanced FP-Growth (4-bin + IANA Ports) | 948 | 9.0 s | 78.66% | 84.77% | 58.61% | 4.50% | 83.30% |
| **FP-Growth + CBA/CMAR — Thuần luật tối ưu** | **Supervised Tree (5-bin) + CBA Pruning + CMAR Voting** *(100% Pure Rules)* | **55** | 37.2 s | 73.29% | 84.28% | **70.78%** | **0.14%** | 73.42% |
| **Hybrid SOC 2 tầng — Thuần luật** | **2-Stage Hierarchical (Benign Guard → Attacks) + CBA + CMAR** | **47** | 33.3 s | 70.81% | 81.92% | 67.47% | **0.11%** | 70.86% |
| **Hybrid SOC 2 tầng — Khuyên dùng** | **2-Stage Rules (`70.9%`) + Random Forest Fallback on Uncovered (`29.1%`)** | **47 + ML** | 33.3 s | **94.73%** | **99.89%** | **90.73%** | 0.47% | **100.00%** |
| **Baseline: Decision Tree** | Scikit-learn (`max_depth=12`, same split) | — | 4.6 s | 94.74% | 99.93% | 91.16% | 0.07% | 100.00% |
| **Baseline: Random Forest** | Scikit-learn (`n_estimators=60`, same split) | — | 1.2 s | 94.74% | 99.93% | 83.36% | 0.03% | 100.00% |

### 2. Stratified 5-Fold Cross-Validation Generalization (`Mean ± Std`)

| Model Evaluated (Leakage-Free 5-Fold CV) | Accuracy | Attack F1 | Macro-F1 | FPR | Coverage |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **FP-Growth (Python) — Cân bằng lớp hiếm (3-bin)** | `78.39% ± 0.33%` | `84.44% ± 0.14%` | `53.57% ± 0.23%` | `4.81% ± 0.12%` | `83.31% ± 0.01%` |
| **FP-Growth (Python) — Tách Port dịch vụ (4-bin)** | `78.69% ± 0.08%` | `84.68% ± 0.07%` | `56.30% ± 2.95%` | `4.49% ± 0.06%` | `83.29% ± 0.01%` |
| **FP-Growth + CBA/CMAR — Thuần luật tối ưu** | `69.45% ± 2.71%` | `84.16% ± 0.07%` | **`60.22% ± 3.27%`** | `0.15% ± 0.04%` | `69.53% ± 2.68%` |
| **Hybrid SOC 2 tầng — Khuyên dùng (Rules + ML Fallback)** | **`94.57% ± 0.06%`** | **`99.87% ± 0.02%`** | **`84.80% ± 3.43%`** | `0.61% ± 0.09%` | **`100.00%`** |
| **Baseline: Decision Tree (`max_depth=12`)** | `94.68% ± 0.03%` | `99.92% ± 0.01%` | `88.09% ± 4.43%` | `0.16% ± 0.06%` | `100.00%` |
| **Baseline: Random Forest (`n_estimators=60`)** | `94.73% ± 0.04%` | `99.94% ± 0.01%` | `84.56% ± 0.46%` | `0.02% ± 0.02%` | `100.00%` |

### 3. Key Scientific Findings
1. **High-Speed In-Memory Pipeline**: Switching entirely to **Polars + MLxtend FP-Growth** executes `134K`-flow training splits in `~9–11s` without JVM startup overhead while retaining exact rule semantics and seamless integration with CBA pruning, CMAR voting, and Hybrid SOC fallback.
2. **High Per-Class Accuracy on Distinct Network Attacks**: Semantic-Port Class-Balanced rules achieve **`91.0%–97.6%` F1-Score** across 8 distinct classes (`DDoS_HOIC 97.6%`, `Bot 96.3%`, `Benign 95.5%`, `DoS_HULK 95.4%`, `Brute_Force_SSH 94.7%`, `DDoS_LOIC_HTTP 92.0%`, `DoS_Slowloris 91.5%`, `DoS_Golden_Eye 91.0%`) and detect rare `Infiltration` (`66.7%` F1).
3. **Why Macro-F1 Plateaus Around 58.6% on 14 Classes**:
   - **Known CSE-CIC-IDS2018 Artifact (`DoS_SlowHTTP` vs `Brute_Force_FTP`)**: In the original dataset, both captures contain identical TCP Port-21 2-packet SYN→RST flows (`duration ≈ 2μs`, `fwd_init_win_bytes = 26883`, `handshake_state = 1`). High-confidence rule mining (`min_confidence ≥ 0.60`) honestly marks these 50/50 ambiguous flows as `Uncovered` instead of guessing.
   - **Layer-7 Web Payloads (`Brute_Force_Web`, `Brute_Force_XSS`, `SQL_Injection`)**: Representing `< 0.3%` of traffic on Port 80, their malicious signatures live in HTTP payload strings rather than coarse Layer-3/4 flow bins.
4. **Generalization Stability**: Extremely tight standard deviations (`±0.08%` Accuracy, `±0.07%` Attack F1 across 5 stratified folds) confirm zero overfitting and consistent out-of-sample reliability.

---

## PostgreSQL Database Schema

| Table | Purpose |
| :--- | :--- |
| `datasets` | Dataset metadata, row/feature counts, missing/corrupt ratios, label distributions, feature statistics, and continuous histograms |
| `mining_jobs` | Execution history, algorithm/preset parameters, train/test sizes, duration, and status |
| `mining_models` | Versioned models storing selected features, frozen train discretization thresholds, item encoding map, input schema, and split paths |
| `association_rules` | Mined rules (`antecedents`, `consequent_label`, `item_count`, `support`, `confidence`, `lift`, `conviction`, `match_count`) |
| `evaluations` | Held-out 30% test metrics, per-class Precision/Recall/F1, multi-class Confusion Matrix, verdict split, and ML baseline comparisons |
| `kfold_validations` | Stratified K-Fold Cross-Validation runs with per-fold metrics and `Mean ± Std` summaries |
| `upload_jobs` | CSV upload history, strict schema validation diagnostics, summary counts, and optional labeled metrics |
| `detection_results` | Per-flow verdicts (`predicted_attack`, `no_alert`, `uncovered`), winning rule, conflict trace, discretized items, and raw feature snapshots |

---

## Backend REST API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/overview` | Aggregated dashboard KPIs, class distribution, evaluation trend, and recent runs |
| `GET` | `/api/datasets` | List profiled datasets |
| `GET` | `/api/datasets/{id}/stats` | Dataset profiling statistics, histograms, and AJAX-filtered feature metrics |
| `POST` | `/api/datasets/profile-local` | Re-profile local Parquet dataset with Polars |
| `GET` | `/api/knowledge/glossary` | Bilingual threat label (14 classes) & network feature (15 attributes) glossary enriched with live PostgreSQL stats |
| `GET` | `/api/mining/presets` | Retrieve Conservative / Balanced / Exploratory presets |
| `POST` | `/api/mining/run` | Execute leakage-free split, discretization, and FP-Growth mining |
| `GET` | `/api/mining/{model_id}/rules` | AJAX search, filter, sort (Lift / Confidence / Support / Items), and paginate rules |
| `GET` | `/api/mining/{model_id}/compare-attacks` | Compare rule count, Lift, Confidence, and top features across attack groups |
| `GET` | `/api/mining/{model_id}/export` | Export model rules as `csv`, `json`, or `pdf` |
| `GET` / `DELETE` | `/api/models` · `/api/models/{id}` | List, inspect frozen thresholds, or delete saved Mining Models |
| `POST` / `GET` | `/api/evaluation/run` · `/api/evaluation` · `/api/evaluation/{id}` | Run or inspect held-out 30% test evaluations and ML baseline comparisons |
| `POST` / `GET` | `/api/evaluation/kfold` | Run or inspect leakage-free Stratified K-Fold Cross-Validation (`Mean ± Std`) |
| `POST` / `GET` | `/api/detection/upload` · `/api/detection` · `/api/detection/{id}` | Upload & validate CSV, run frozen-threshold detection, list detection history |
| `GET` | `/api/detection/{id}/flows` | AJAX filterable/paginated per-flow detection table with forensic detail payload |
| `GET` | `/api/detection/sample-csv` | Download real unseen test flows CSV (unlabeled or labeled) for testing |
| `GET` | `/api/reports` · `/api/reports/{report_id}/export` | Unified report history and `csv` / `json` / `pdf` export |

---

## Project Structure

```text
ThreatMiner/
├── .agents/                    # Engineering governance rules & changelog (SYSTEM_FEATURES.md gitignored)
├── backend/
│   ├── app/
│   │   ├── api/                # FastAPI route modules (overview, datasets, knowledge, mining, evaluation, detection, reports)
│   │   ├── core/               # Config (.env), Enums, SQLAlchemy DB, cybersecurity feature & glossary catalogs
│   │   ├── models/             # PostgreSQL ORM entities (8 tables)
│   │   ├── repositories/       # Data access repositories
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   └── services/           # Dataset downloader, Polars profiler, discretizer, FP-Growth,
│   │                           # class-balanced miner, CBA pruner, CMAR rule matcher, hybrid fallback,
│   │                           # baselines, K-Fold CV, CSV detection, PDF export
│   ├── scripts/
│   │   ├── download_dataset.py                  # Downloads & profiles BCCC-CSE-CIC-IDS2018 via HF Parquet API
│   │   ├── seed_initial_models.py               # Seeds Python MLxtend FP-Growth models, evaluations & CSV test
│   │   ├── run_fpgrowth_kfold_experiments.py    # Runs Class-Balanced FP-Growth & Stratified 5-Fold CV benchmarks
│   │   ├── run_advanced_rule_benchmarks.py      # Runs Package 1 (CBA+CMAR) & Package 2 (Hybrid SOC) benchmarks
│   │   └── generate_and_test_stealth_csvs.py    # Generates & audits 4 hard-to-detect stealth CSV stress tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                # 7 Next.js App Router pages (/, /datasets, /glossary, /mining, /evaluation, /detection, /reports)
│   │   ├── components/         # Custom SVG icons, DashboardShell, Mining/Evaluation/K-Fold/Detection UI modules
│   │   ├── context/            # Synchronized VI/EN LanguageContext
│   │   ├── lib/                # Typed AJAX API client, i18n dictionary, human-readable formatters
│   │   └── types/              # Strict TypeScript enums & domain interfaces
│   ├── package.json
│   └── .env.example
├── docs/
│   └── screenshots/            # High-resolution demo UI screenshots embedded in README.md
└── scripts/                    # PowerShell launch helpers (Postgres, FastAPI, Next.js)
```

---

## Setup & Installation

### Prerequisites
- **Python 3.11–3.13** (`uv` recommended)
- **PostgreSQL 16–18**
- **Node.js 20+** and **npm**

### 1. Clone & Configure Environment
```powershell
git clone https://github.com/DuyLinh0212/ThreatMiner.git
cd ThreatMiner
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```
Update `DATABASE_URL` in `backend/.env` to match your local PostgreSQL installation.

### 2. Install Backend & Frontend Dependencies
```powershell
# Backend
uv venv backend\.venv --python 3.13
uv pip install --python backend\.venv\Scripts\python.exe -r backend\requirements.txt

# Frontend
Set-Location frontend
npm install
npm run build
Set-Location ..
```

### 3. Start PostgreSQL, Download Dataset & Run Initial Experiments
```powershell
# Start PostgreSQL (or use your local PostgreSQL service)
.\scripts\start_postgres.ps1

# Download BCCC-CSE-CIC-IDS2018 parquet shards & profile via Polars
backend\.venv\Scripts\python.exe backend\scripts\download_dataset.py

# Train initial Python MLxtend FP-Growth models, 70/30 evaluations, and sample CSV detection
backend\.venv\Scripts\python.exe backend\scripts\seed_initial_models.py

# (Optional) Run Class-Balanced FP-Growth & Stratified 5-Fold Cross-Validation benchmarks
backend\.venv\Scripts\python.exe backend\scripts\run_fpgrowth_kfold_experiments.py
```

### 4. Launch Backend & Dashboard
```powershell
.\scripts\start_backend.ps1    # FastAPI on http://127.0.0.1:8000 (Swagger at /docs)
.\scripts\start_frontend.ps1   # Next.js on http://127.0.0.1:3000
```

---

## Citation & Dataset Credit
- **BCCC-CSE-CIC-IDS2018**: Shafi, M., Lashkari, A. H., & Roudsari, A. H. (2025). *Toward Generating a Large Scale Intrusion Detection Dataset and Intruders Behavioral Profiling Using Network and Transportation Layers Traffic Flow Analyzer (NTLFlowLyzer)*. Journal of Network and Systems Management, Springer.
- **HuggingFace Parquet Mirror**: [`init5iv3/BCCC-CSE-CIC-IDS2018`](https://huggingface.co/datasets/init5iv3/BCCC-CSE-CIC-IDS2018) (MIT License).
