# ThreatMiner Change History

All completed tasks are logged chronologically below.

## [2026-12-31] Task 1 — Project Governance & Workspace Initialization
- Created `.agents/rules/project-rules.md` and root `AGENTS.md` enforcing all engineering, UI, naming, security, and testing rules from `Rule_CoBan.txt`.
- Created `.agents/CHANGELOG.md` and gitignored private `.agents/SYSTEM_FEATURES.md`.
- Configured `.gitignore` excluding secrets, `.agents/SYSTEM_FEATURES.md`, `.pgdata/`, virtualenvs, build outputs, and raw data files.

## [2026-12-31] Task 2 — PostgreSQL 18 & Python/PySpark Environment Setup
- Initialized local PostgreSQL 18 cluster (`.pgdata`) and provisioned `threatminer` database and role via environment configuration (`backend/.env`).
- Created Python 3.13 virtual environment (`backend/.venv`) with PySpark 4.3, Polars 2.2, Pandas, PyArrow, MLxtend, Scikit-learn, FastAPI, SQLAlchemy 2, Psycopg 3, and ReportLab.

## [2026-12-31] Task 3 — BCCC-CSE-CIC-IDS2018 Dataset Download & PySpark Profiling
- Built `backend/app/services/dataset_downloader_service.py` and `backend/scripts/download_dataset.py` querying the HuggingFace `init5iv3/BCCC-CSE-CIC-IDS2018` parquet shards across all 12 shards.
- Extracted 192,148 real network flow records across all 14 traffic classes (`Benign`, `Bot`, `DoS_HULK`, `DoS_SlowHTTP`, `DoS_Golden_Eye`, `DoS_Slowloris`, `DDoS_LOIC_HTTP`, `DDoS_HOIC`, `Brute_Force_SSH`, `Brute_Force_FTP`, `Brute_Force_Web`, `Brute_Force_XSS`, `SQL_Injection`, `Infiltration`) with 53 network flow features.
- Profiled dataset via PySpark 4.3 + Polars and persisted full class distributions, missing/infinite ratios, feature statistics, and continuous histograms into PostgreSQL `datasets`.

## [2026-12-31] Task 4 — Core Data Mining, Evaluation, Detection & Reporting Backend
- Implemented leakage-free discretization (`discretizer_service.py`) fitting Quantile / Equal Width thresholds strictly on 70% stratified train split and freezing thresholds into `mining_models`.
- Implemented PySpark MLlib FP-Growth & MLxtend FP-Growth mining (`fpgrowth_mining_service.py`) with Label strictly on rule RHS.
- Implemented rule conflict resolution (`rule_matcher_service.py`) separating `Predicted Attack`, `No Alert`, and `Uncovered`.
- Implemented held-out 30% test evaluation (`evaluation_service.py`) with multi-class Confusion Matrix, per-class Precision/Recall/F1, Macro-F1, FPR, Coverage, and Decision Tree / Random Forest baselines (`baseline_classifier_service.py`).
- Implemented strict CSV schema validation and threat detection (`csv_detection_service.py`) plus CSV/JSON/PDF report exporter (`report_export_service.py`).
- Implemented FastAPI REST routers (`routes_overview.py`, `routes_datasets.py`, `routes_mining.py`, `routes_evaluation.py`, `routes_detection.py`, `routes_reports.py`) with PostgreSQL ORM repositories.

## [2026-12-31] Task 5 — Real Model Training & Pipeline Verification
- Executed `backend/scripts/seed_initial_models.py` training 3 real PySpark MLlib FP-Growth models (`Balanced`, `Conservative`, `Exploratory EqualWidth`), running held-out 30% test evaluations with ML baselines, and verifying unseen unlabeled CSV detection (`1,200` flows).

## [2026-12-31] Task 6 — Next.js Cybersecurity Dashboard & End-to-End Verification
- Built Next.js 15 + React 19 + Tailwind CSS + Recharts dark cybersecurity dashboard across all 6 pages (`/`, `/datasets`, `/mining`, `/evaluation`, `/detection`, `/reports`).
- Crafted 100% custom SVG icon library (`frontend/src/components/icons/ThreatIcons.tsx`) with zero default icon library dependencies.
- Implemented centralized synchronized Vietnamese/English dictionary (`frontend/src/lib/i18n.ts`), AJAX filtering/search across all lists, Flow Forensic Inspection modal, Confusion Matrix heatmap, and CSV/JSON/PDF exports.
- Verified clean `next build` production compilation, live API responses, schema-rejection negative test, and live rendered UI screenshots.

## [2026-12-31] Task 7 — Targeted UI Polish & Full Baseline Coverage
- Populated Decision Tree and Random Forest baseline comparisons across all 3 seeded test evaluations and added a comparative baseline metrics table beneath the chart in `frontend/src/app/evaluation/page.tsx`.
- Fixed chart bar animation rendering, Y-axis label widths, Overview X-axis label padding, duration unit spacing, and `"Others"` donut aggregation in `frontend/src/app/page.tsx` and `frontend/src/app/evaluation/page.tsx`.
- Fixed badge wrapping (`whitespace-nowrap`), mobile table horizontal scroll width, and synchronized bilingual `"báo cáo" / "reports"` counter in `frontend/src/app/reports/page.tsx` and `frontend/src/lib/i18n.ts`.

## [2026-12-31] Task 8 — Full Responsive Refinement & GitHub Push
- Rebuilt `/detection` CSV upload dropzone into a stacked 2-row responsive panel so drop instructions and sample/analyze actions never compress on split-pane (`768px–1024px`) or mobile (`390px`) screens.
- Enforced `min-w` horizontal table scrolling, `whitespace-nowrap` badges/timestamps/buttons, and adaptive responsive controls across `/`, `/datasets`, `/mining`, `/evaluation`, `/detection`, and `/reports`.
- Verified split-pane and mobile rendering, confirmed `.agents/SYSTEM_FEATURES.md` and `.env` files are excluded via `.gitignore`, and pushed repository to `https://github.com/DuyLinh0212/ThreatMiner.git`.

## [2026-12-31] Task 9 — Apriori Engine, Class-Balanced Rare-Attack Mining, Semantic Ports, Stratified K-Fold CV & Complete README
- Added `AlgorithmType.MLXTEND_APRIORI` (`mlxtend.frequent_patterns.apriori`) alongside Spark MLlib FP-Growth and MLxtend FP-Growth in `fpgrowth_mining_service.py` and `MiningBuilderPanel.tsx`.
- Added `class_balanced_miner.py` (Class-Balanced Rare-Attack Mining) and Semantic Service-Port Discretization (`FTP21`, `SSH22`, `DNS53`, `HTTP80`, `HTTPS443`, `RDP3389`, `HTTP8080`) in `discretizer_service.py`, lifting 14-class Macro-F1 from `54.03%` to `58.61%`.
- Implemented leakage-free Stratified K-Fold Cross-Validation (`kfold_validation_service.py`, `kfold_validations` PostgreSQL table, `POST/GET /api/evaluation/kfold`, and `KFoldValidationPanel.tsx`) reporting `Mean ± Std` generalization metrics across folds.
- Rewrote `README.md` with full architecture, dataset specs, experimental comparison tables (FP-Growth vs Apriori vs Class-Balanced vs Baselines + 5-Fold CV), database schema, REST API reference, and setup guide.

## [2026-12-31] Task 10 — Package 1 (Pure CBA+CMAR) & Package 2 (Two-Stage Hybrid SOC)
- Implemented **Package 1 (Pure Association Rules)**: `DiscretizationMethod.SUPERVISED_TREE` (entropy + balanced class weights fitted strictly on Train in `discretizer_service.py`), `cba_pruner_service.py` (CBA Database Coverage Pruning), and `ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING` (`rule_matcher_service.py`) — lifting pure-rule 14-class Macro-F1 from `54.03%` to `70.78%` with only `55` pruned rules and `0.14%` FPR.
- Implemented **Package 2 (Hybrid SOC)**: `mine_hierarchical_two_stage_rules` (`class_balanced_miner.py`) and `hybrid_fallback_service.py` (Random Forest fallback strictly for `Uncovered` flows, wired into `/evaluation`, `/evaluation/kfold`, and `/detection/upload`) — achieving `94.73%` Accuracy, `99.89%` Attack F1, `90.73%` Macro-F1, `100.0%` Coverage, and `0.47%` FPR (`94.57% ± 0.06%` Acc on 5-Fold CV).
- Updated Mining Builder, Saved Models, Evaluation, K-Fold, and CSV Detection UI controls (`Supervised Tree`, `CBA Pruning`, `2-Stage`, `CMAR Weighted Voting`, `Hybrid SOC ML Fallback`, `ML-FALLBACK` badge) with full VI/EN sync and updated `README.md`.

## [2026-12-31] Task 11 — Hard-to-Detect Stealth Attack CSV Stress-Test Suite
- Added `backend/scripts/generate_and_test_stealth_csvs.py` generating 4 real unseen stealth-attack CSV scenarios (1% needle-in-haystack, low-and-slow DoS, Layer-7 Port-80 rare web/SQLi/XSS/Infiltration, and ambiguous Port-21 + C2 Botnet mix) under `data/exports/stress_test_csvs/` and auditing blind live detections via `POST /api/detection/upload` for both Pure CBA+CMAR and Hybrid SOC modes.

## [2026-12-31] Task 12 — Human-Readable Model Naming, Labels & Features Glossary Tab, and Dark Chart Tooltip Contrast Fix
- Renamed all 10 persisted Mining Models & Jobs in PostgreSQL to intuitive human-readable Vietnamese names and aligned model names across `MiningBuilderPanel.tsx` (auto-suggested by engine/preset/mode) and all 4 backend seed/benchmark/stress-test scripts.
- Created bilingual Threat & Feature Knowledge Catalog (`backend/app/core/knowledge_catalog.py`, `backend/app/api/routes_knowledge.py` exposing `GET /api/knowledge/glossary`) enriched with live PostgreSQL dataset record counts, percentages, and feature min/median/max/distinct statistics.
- Built the new **Labels & Features Glossary** tab (`/glossary`, `frontend/src/app/glossary/page.tsx`, `GlossaryCards.tsx`, custom SVG `GlossaryNavIcon`) with AJAX debounced search, attack category/severity/feature-group filters, VI/EN synchronization, and responsive split-pane/mobile grid layout.
- Fixed Recharts dark-on-dark tooltip text contrast across all 10 charts in the application via centralized `DARK_CHART_TOOLTIP_PROPS` (`frontend/src/lib/chartTheme.ts`, `#F8FAFC` item text & `#CBD5E1` label text on `#0B1224`) and `.recharts-tooltip-*` fallback styling in `globals.css`.
- Updated `README.md` with the `/glossary` module, `GET /api/knowledge/glossary` endpoint, and stealth stress-test scripts, and verified all 3 updated areas live in browser.

## [2026-12-31] Task 13 — Complete Removal of Apriori Engine & Database Records
- Purged all 3 Apriori models (`#4`, `#5`, `#8`), `2,702` associated rules, `3` evaluations, `1` K-Fold validation run, `3` mining jobs, and corresponding parquet split files from PostgreSQL and local storage.
- Removed `AlgorithmType.MLXTEND_APRIORI` and all Apriori code paths from backend (`enums.py`, `fpgrowth_mining_service.py`, `class_balanced_miner.py`, `routes_reports.py`) and frontend (`threatminer.ts`, `i18n.ts`, `MiningBuilderPanel.tsx`, `SavedModelsPanel.tsx`).
- Replaced `backend/scripts/run_apriori_and_kfold_experiments.py` with `backend/scripts/run_fpgrowth_kfold_experiments.py` and updated `README.md` and `.agents/SYSTEM_FEATURES.md` so the platform focuses strictly on Spark MLlib FP-Growth and Python MLxtend FP-Growth.

## [2026-12-31] Task 14 — Complete Removal of PySpark Engine, Models & JVM Dependency
- Purged all 3 Spark models (`#1`, `#2`, `#3`), `1,685` rules, `3` evaluations, `1` K-Fold run, `1` upload job (`1,200` detection rows), `3` mining jobs, and split parquet folders from PostgreSQL and local storage.
- Deleted `backend/app/services/spark_session_manager.py`, removed `pyspark` from `backend/requirements.txt`, removed `JAVA_HOME` / `SPARK_*` from `config.py` and `.env.example`, and migrated `dataset_profiler_service.py` to pure Polars (`profile_parquet_dataset_with_polars`).
- Removed `AlgorithmType.SPARK_FPGROWTH` and all Spark branches from backend (`enums.py`, `fpgrowth_mining_service.py`, `kfold_validation_service.py`, `mining_schemas.py`, `routes_reports.py`, scripts) and frontend (`threatminer.ts`, `DashboardShell.tsx`, `MiningBuilderPanel.tsx`, `SavedModelsPanel.tsx`, `i18n.ts`, `layout.tsx`, renamed `PlaySparkIcon` to `PlayActionIcon`).
- Updated `README.md` and `.agents/SYSTEM_FEATURES.md` to reflect the pure high-speed Polars + MLxtend FP-Growth + Scikit-learn stack.

## [2026-12-31] Task 15 — README UI Screenshot Showcase & GitHub Publish
- Captured 8 high-resolution (`1440×900`) live screenshots across all 7 ThreatMiner pages (`01-overview.png` through `08-reports-history.png`) under `docs/screenshots/`.
- Added a structured **Dashboard Preview** showcase section to `README.md` covering Overview, Dataset Explorer, Labels & Features Glossary, Mining Builder, Association Rules Explorer, Evaluation & Confusion Matrix, CSV Detection, and Reports History.

## [2026-12-31] Task 16 — Purge AGENTS.md from Git History & Gitignore
- Rewrote repository history via `git filter-branch` and pruned `refs/original` + reflogs so `AGENTS.md` is completely erased from every commit in history.
- Added `AGENTS.md` to `.gitignore` while keeping the local workspace file intact, and force-pushed cleaned `main` branch to GitHub.
