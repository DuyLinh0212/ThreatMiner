# ThreatMiner — Cybersecurity Pattern Mining & Network Anomaly Detection

ThreatMiner is a full-stack cybersecurity analytics platform built for Association Rule Mining (FP-Growth) and network traffic anomaly detection on the **BCCC-CSE-CIC-IDS2018** dataset.

## Architecture

1. **Presentation Layer (`frontend/`)**: Next.js 15, React 19, TypeScript, Tailwind CSS, Recharts, custom SVG icon library, synchronized Vietnamese/English UI.
2. **Application Layer (`backend/app/api/`)**: FastAPI REST API orchestrating dataset profiling, mining pipelines, test evaluation, CSV detection, and CSV/JSON/PDF report generation.
3. **Processing Layer (`backend/app/services/`)**: PySpark 4 + Spark MLlib FP-Growth, Polars/Pandas, MLxtend FP-Growth, Scikit-learn Decision Tree & Random Forest baselines.
4. **Storage Layer**: Local Parquet datasets + PostgreSQL 18 (`datasets`, `mining_jobs`, `mining_models`, `association_rules`, `evaluations`, `upload_jobs`, `detection_results`).

## Quick Start

1. **Configure Environment**
   - Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local`.
2. **Start PostgreSQL 18**
   ```powershell
   .\scripts\start_postgres.ps1
   ```
3. **Download & Profile BCCC-CSE-CIC-IDS2018**
   ```powershell
   backend\.venv\Scripts\python.exe backend\scripts\download_dataset.py
   ```
4. **Seed Real Mining Models & Test Evaluations**
   ```powershell
   backend\.venv\Scripts\python.exe backend\scripts\seed_initial_models.py
   ```
5. **Start FastAPI Backend & Next.js Frontend**
   ```powershell
   .\scripts\start_backend.ps1
   .\scripts\start_frontend.ps1
   ```
   Open `http://127.0.0.1:3000`.
