# ThreatMiner Project Engineering & UI Rules

## 1. Task Tracking & Documentation
- **Change Log Requirement**: Every completed task MUST be recorded in `.agents/CHANGELOG.md` with date, task summary, changed files, and verification notes.
- **System Feature Inventory**: Maintain `.agents/SYSTEM_FEATURES.md` documenting every system feature with:
  - Feature name
  - Database tables used
  - Purpose
  - Web / application location (route and component)
  - Backend API endpoints called
- **Security of Feature Inventory**: `.agents/SYSTEM_FEATURES.md` MUST remain listed in `.gitignore` and MUST NEVER be committed or pushed to GitHub.

## 2. UI / UX Architecture & Theme
- **Color Theme**: Follow the dark cybersecurity SOC aesthetic:
  - Primary Canvas: `#090D16`
  - Secondary Surface: `#0F1629`
  - Card Surface: `#131C31`
  - Border Hairline: `#1F2D4A`
  - Primary Accent (Indigo/Violet): `#6366F1` / `#7C5CFF`
  - Info / Telemetry Accent (Cyan/Blue): `#38BDF8` / `#3B82F6`
  - Normal / Benign Accent (Emerald): `#10B981`
  - Warning / Suspicious Accent (Amber): `#F59E0B`
  - Critical / Attack Accent (Crimson): `#F43F5E`
- **No Boilerplate AI Headings**: When navigating to a page or tab, NEVER render generic redundant title + description banners (e.g. "Association Rules List — View and manage all mined rules..."). Open directly into crisp functional controls, KPI telemetry, and workspaces.
- **Balanced Density & Responsiveness**: Every view must balance information density (neither cluttered nor empty) and remain fully responsive across desktop, tablet, and mobile viewports.
- **Custom SVG Icons Only**: NEVER install or import third-party default icon packages (`lucide-react`, `heroicons`, `react-icons`, `fontawesome`, etc.). Every icon MUST be authored as a clean custom SVG component in `frontend/src/components/icons/`.
- **Unified Typography**: Enforce a single coherent font system across the entire application with consistent scale, weight hierarchy, and tabular numbers for telemetry metrics.
- **No Code Rendered in UI**: Never expose raw source code, raw JSON payloads, or unformatted technical identifiers directly in user-facing UI elements.
- **Language Synchronization**: Every UI addition or update MUST update all supported locales in the centralized i18n dictionary simultaneously so no mixed or untranslated strings appear.

## 3. Data Authenticity & Interactive Filtering
- **Zero Fake Data**: Never fabricate or hardcode placeholder metrics, charts, or rows. Always query the live backend API; when no records exist, render the synchronized empty state (`Chưa có dữ liệu` / `No data available`).
- **Zero Hardcoding**: Keep connection strings, ports, dataset paths, model presets, and feature registries driven by environment configuration, enums, or database records.
- **AJAX Filtering & Search**: Every search input, list view, and creation flow MUST provide relevant filters and execute asynchronously via `fetch` without triggering page reloads.

## 4. Code Craftsmanship & API Design
- **Descriptive Naming (`Verb + Object + Context`)**: All functions, services, repositories, and route handlers must clearly describe action, target, and context (e.g. `getDatasetStatsById`, `runFpgrowthMiningJob`, `evaluateModelOnTestSplit`, `detectThreatsInUploadedCsv`, `exportAnalysisReportById`).
- **Enum-First Modeling**: Use Python `Enum` and TypeScript `enum` / const-enum unions for all domain statuses, algorithms, discretization modes, presets, traffic labels, severity levels, and export formats.
- **Function Size Discipline**: Keep every function concise and under 100 lines. Decompose larger pipelines into clean single-responsibility helpers.
- **Clean Comments**: Never include meta-comments such as "Chức năng này lấy từ nguồn cung cấp của người dùng" or "Dữ liệu được mô phỏng".
- **Secret Hygiene**: Never expose internal keys, passwords, tokens, or connection secrets in code, logs, client bundles, or API responses.

## 5. Workspace Hygiene & Targeted Testing
- **Zero Junk Files**: Remove any temporary, debug, or scratch files before concluding a task.
- **Scoped Verification**: Only test features touched or affected by the current task; do not waste time re-testing already verified unaffected modules.
