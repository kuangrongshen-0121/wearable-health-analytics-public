# Wearable Health Analytics (Public Synthetic Demo)

> **Privacy-first Data Analyst portfolio project** demonstrating reproducible wearable-style time-series aggregation, Matplotlib visualization, typed Excel reporting, and automated verification. Every dataset, chart, workbook, and analytical finding in this package is generated strictly from **deterministic synthetic demo data** — **non-clinical demonstration only, with no real personal health data included**.

## Project Overview

This repository presents the public-safe synthetic analytics showcase for Wearable Health Analytics. Rather than publishing personal wearable exports, it demonstrates **data cleaning** (`scripts/clean_synthetic_demo.py`), **cross-table reconciliation** (`scripts/generate_public_demo.py` + `scripts/verify_public_excel_demo.py`), and **stakeholder presentation** (Matplotlib charts, typed Excel reporting, and Markdown summaries) using purely fictional synthetic datasets and isolated unit tests (`tests/`).

## Problem Statement

Analytics workflows over wearable activity data must balance clear stakeholder reporting with strict privacy and period-boundary accuracy:

1. Aggregating daily series across calendar weeks and months without misinterpreting trailing partial weeks.
2. Comparing workout frequency alongside total and average session duration rather than relying on counts alone.
3. Enforcing single-source reconciliation across CSV tables, visual charts, Markdown summaries, and typed Excel sheets.

---

## Visual Preview (Synthetic Demo)

> **Synthetic Demo Notice:** Both charts below are generated strictly from deterministic fictional data in [`data/sample/`](data/sample/) via `scripts/generate_public_demo.py`. They demonstrate visual reporting design only and do **not** represent real health records.

### Daily Active Energy Trend *(Synthetic Demo)*

![Synthetic Daily Active Energy Trend (Synthetic Demo)](outputs_public/figures/synthetic_daily_active_energy.png)

*Figure 1 (Synthetic Demo): 60-day fictional daily active energy series (`2024-01-01` through `2024-02-29`, leap year) generated from a deterministic sinusoidal baseline in `data/sample/synthetic_daily_summary.csv`.*

### Workout Type Distribution *(Synthetic Demo)*

![Synthetic Workout Type Distribution (Synthetic Demo)](outputs_public/figures/synthetic_workout_distribution.png)

*Figure 2 (Synthetic Demo): Fictional workout frequency across four activity categories (`52` total sessions) from `data/sample/synthetic_workout_summary.csv`.*

---

## Sample Analytical Findings (Synthetic Demo Only)

> **Disclaimer:** All numbers below are computed strictly from the deterministic synthetic CSV files in [`data/sample/`](data/sample/). They illustrate multi-metric analytical interpretation only and **must not** be read as real personal health metrics or clinical insights.

1. **Workout frequency vs. average session duration** (`data/sample/synthetic_workout_summary.csv`):
   - Across **52** synthetic workouts totaling **3,100 minutes**, **Walking** leads in both session count (**23/52**, **44.2%**) and total duration (**1,200 min**, **38.7%**, averaging **52.2 min/session**).
   - Conversely, **Badminton** has the fewest recorded sessions (**7/52**, **13.5%**) yet the highest average duration per session (**85.0 min/session**; **595 min** total, **19.2%** of total duration), compared with **Strength Training** (**13** sessions, **785 min**, **25.3%**, **60.4 min/session**) and **Cycling** (**9** sessions, **520 min**, **16.8%**, **57.8 min/session**).
   - *Analytical takeaway:* Ranking activities by session count alone understates longer sessions; comparing workout frequency (`workout_count`) with total duration (`total_duration_min`) and average duration per session gives a clearer view of time allocation.

2. **Cyclical daily variation and partial-week boundary effects** (`data/sample/synthetic_daily_summary.csv`, `data/sample/synthetic_weekly_summary.csv`, `data/sample/synthetic_monthly_summary.csv`):
   - Across the **60** consecutive valid calendar days (`2024-01-01` through `2024-02-29`, leap year), daily active energy averages **690.4 kcal/day**, ranging from **493 kcal** (`2024-01-27`) to **839 kcal** (`2024-02-15`) — a **346 kcal** spread shaped by the demo's deterministic sinusoidal wave, totaling **41,422 kcal** across daily, weekly, and monthly tables.
   - Across the **8** complete Monday–Sunday weeks (`Synthetic Week 1`–`Synthetic Week 8`), weekly active energy ranges from **3,817 kcal** (`Synthetic Week 4`) to **5,561 kcal** (`Synthetic Week 2`), averaging **4,865.0 kcal/week**. By contrast, `Synthetic Week 9` (`2024-02-26`–`2024-02-29`) totals **2,502 kcal** across **4** days (`is_partial_period=True`), while the two complete calendar months (`2024-01`: **31** days, **21,056 kcal**, **27** workouts, **1,630 min**; `2024-02`: **29** days, **20,366 kcal**, **25** workouts, **1,470 min**) both have `is_partial_period=False`.
   - *Analytical takeaway:* Time-series rollups require explicit complete-period vs. partial-period flags so trailing partial weeks are not misread as sudden activity drops.

### Synthetic Demo Scope & Known Limitations

- **Single-source reconciliation:** Daily, Monday–Sunday weekly, and calendar-month active energy (`41,422 kcal` total) all aggregate from the same 60-day fictional daily base (`2024-01-01`–`2024-02-29`). Workout-type, weekly, and monthly workout totals (`52` sessions, `3,100 min`) all aggregate from the same deterministic in-memory workout schedule.
- **Summary-only workout granularity:** Individual workout session rows are not published as a separate CSV, so per-week or per-month breakdowns by workout type cannot be derived from the four summary CSVs alone.

---

## Data Cleaning Demo (Independent 3-Day Synthetic Mini-Case)

> **Separate Dataset Notice:** This cleaning mini-case uses an independent 16-row fictional raw activity log (`2024-03-01`–`2024-03-03`) in [`data/cleaning_demo/synthetic_raw_activity_log.csv`](data/cleaning_demo/synthetic_raw_activity_log.csv) to show how dirty wearable records are cleaned before aggregation. It is **not** the same dataset as the 60-day (`2024-01-01`–`2024-02-29`) portfolio charts and Excel workbook above.

Running [`scripts/clean_synthetic_demo.py`](scripts/clean_synthetic_demo.py) (pure Python standard library) deduplicates records, normalizes timestamps to UTC, drops unparseable dates, nulls out-of-range sensor outliers without discarding valid sibling fields, and preserves genuine missing values as empty (`""`) instead of filling them with `0`.

### Before vs. After Cleaning Summary

| Metric | Raw Input | Cleaned Output | Rule Applied |
| :--- | ---: | ---: | :--- |
| **Total rows** | 16 | 12 | Dropped 2 exact duplicates (`R001`, `R005`) and 2 invalid timestamps (`2024-02-30`, `not-a-timestamp`) |
| **Daily UTC summary rows** | — | 3 | Aggregated by UTC date (`2024-03-01` to `2024-03-03`), including midnight-crossing timezone conversion (`-05:00` → UTC) |
| **Outlier values nulled to empty** | 6 | 0 | `heart_rate_bpm` outside `[25, 240]` (3), `active_energy_kcal` outside `[0, 10000]` (2), `step_count < 0` (1) |
| **Genuine missing cells preserved** | 4 | 4 (+6 nulled = 10 empty) | Missing cells stay blank (`""`), never imputed with `0` |

### Record-Level Before & After Examples

| Record | Raw Input | Action Taken | Cleaned Output |
| :--- | :--- | :--- | :--- |
| `R001` (duplicate) | `2024-03-01T08:00:00Z`, `210 kcal`, `74 bpm`, `3200` (×2) | Exact duplicate removed | 1st row kept; 2nd identical row dropped |
| `R005` (timezone) | `2024-03-01T21:30:00-05:00`, `160 kcal`, `76 bpm`, `1800` (×2) | Duplicate dropped + UTC shift | `2024-03-02T02:30:00Z` (`utc_date = 2024-03-02`) |
| `R009` / `R010` | `2024-02-30T10:00:00Z` / `not-a-timestamp` | Invalid timestamp rejected | Entire rows dropped |
| `R004` / `R006` | `HR = 310 bpm` / `HR = 12 bpm` | Out-of-range HR nulled | `heart_rate_bpm = ""` (valid energy & steps preserved) |
| `R007` / `R008` | `energy = -45 kcal` / `energy = 15000 kcal` | Out-of-range energy nulled | `active_energy_kcal = ""` (valid HR & steps preserved) |
| `R012` / `R013` / `R014` (`2024-03-03`) | `steps = -300`, `HR = 295`, 2 missing HRs | `steps` & `HR` nulled; missing kept | `2024-03-03` daily `mean_heart_rate_bpm = ""` (not `0.0`) |

**Why missing values are never treated as zero:** Imputing missing or nulled heart-rate readings as `0` invents impossible `0 bpm` measurements and drags down daily averages; on `2024-03-03`, leaving `mean_heart_rate_bpm` blank accurately signals "no valid heart-rate reading recorded" rather than `0.0 bpm`. Similarly, filling missing energy as `0 kcal` conflates sensor dropout with inactivity.

- **Cleaning demo assets:** [`data/cleaning_demo/synthetic_raw_activity_log.csv`](data/cleaning_demo/synthetic_raw_activity_log.csv) | [`scripts/clean_synthetic_demo.py`](scripts/clean_synthetic_demo.py) | [`outputs_public/cleaning_demo/cleaned_activity_log.csv`](outputs_public/cleaning_demo/cleaned_activity_log.csv) | [`outputs_public/cleaning_demo/cleaned_daily_summary.csv`](outputs_public/cleaning_demo/cleaned_daily_summary.csv) | [`outputs_public/cleaning_demo/cleaning_quality_summary.md`](outputs_public/cleaning_demo/cleaning_quality_summary.md)

---

## Public Demo Assets

| Category | File | Description |
| :--- | :--- | :--- |
| **Synthetic Data** | [`data/sample/synthetic_daily_summary.csv`](data/sample/synthetic_daily_summary.csv) | 60-day fictional daily series (`2024-01-01`–`2024-02-29`: energy, heart rate, steps, distance) |
| **Synthetic Data** | [`data/sample/synthetic_weekly_summary.csv`](data/sample/synthetic_weekly_summary.csv) | 9-row Monday–Sunday weekly rollup with `week_start`, `week_end`, `days_in_period`, `is_partial_period` (`Synthetic Week 9` is 4-day partial) |
| **Synthetic Data** | [`data/sample/synthetic_monthly_summary.csv`](data/sample/synthetic_monthly_summary.csv) | 2-row calendar-month rollup (`2024-01` 31d, `2024-02` 29d) reconciled from the daily base & workout schedule |
| **Synthetic Data** | [`data/sample/synthetic_workout_summary.csv`](data/sample/synthetic_workout_summary.csv) | 4-row workout count and duration summary by activity type (`52` workouts, `3,100 min`) |
| **Public Chart** | [`outputs_public/figures/synthetic_daily_active_energy.png`](outputs_public/figures/synthetic_daily_active_energy.png) | Synthetic daily active energy line chart (`2024-01-01` to `2024-02-29`) |
| **Public Chart** | [`outputs_public/figures/synthetic_workout_distribution.png`](outputs_public/figures/synthetic_workout_distribution.png) | Synthetic workout type bar chart (`52` sessions) |
| **Excel Demo** | [`outputs_public/excel/synthetic_health_analytics_summary.xlsx`](outputs_public/excel/synthetic_health_analytics_summary.xlsx) | Multi-sheet typed synthetic workbook built from the same `data/sample/` CSVs |
| **Public Report** | [`outputs_public/reports/portfolio_public_report.md`](outputs_public/reports/portfolio_public_report.md) | Synthetic public summary note reconciled with `data/sample/` totals |

---

## Quickstart: Running & Verifying the Public Demo

### 1. Python Environment & Dependencies

- **Python version:** Python **3.10+** is recommended (`requirements.txt` specifies `matplotlib>=3.8` and `openpyxl>=3.1`).
- **What works with Python alone after a normal clone:**
  - Standard library runs the standalone 3-day synthetic cleaning demo (`scripts/clean_synthetic_demo.py`) and its tests (`tests/test_clean_synthetic_demo.py`).
  - `matplotlib` runs `scripts/generate_public_demo.py` (regenerating the 4 synthetic CSVs, 2 PNG charts, and Markdown notes) and `tests/test_public_demo.py`.
  - `openpyxl` (included in `requirements.txt`) runs the read-only Excel regression verifier (`scripts/verify_public_excel_demo.py`) against the included workbook and runs `tests/test_verify_public_excel_demo.py`.
- **Viewing vs. rebuilding the Excel workbook:** You can open or verify the included [`outputs_public/excel/synthetic_health_analytics_summary.xlsx`](outputs_public/excel/synthetic_health_analytics_summary.xlsx) directly with Python/Excel without Node.js. However, **rebuilding** the `.xlsx` file from CSVs is **optional and has external dependencies**: `scripts/generate_public_excel_demo.mjs` requires Node.js and an externally resolvable `@oai/artifact-tool` package, which a standard clone plus `pip install -r requirements.txt` does **not** provide.

### 2. Run the Public Demo & Tests in an External Temporary Directory

Use an output directory **outside** the repository so temporary runs stay clean and untracked files are never left inside the project tree.

**macOS / Linux (`bash` / `zsh`):**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

OUT_DIR=$(mktemp -d "${TMPDIR:-/tmp}/wearable_public_demo.XXXXXX")
python scripts/generate_public_demo.py --output-root "$OUT_DIR"
python scripts/clean_synthetic_demo.py --output-dir "$OUT_DIR/cleaning_demo"
python -m unittest -v tests/test_public_demo.py tests/test_clean_synthetic_demo.py
python scripts/verify_public_excel_demo.py --candidate-root .
python -m unittest -v tests/test_verify_public_excel_demo.py
```

**Windows (`PowerShell`):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$OutDir = Join-Path $env:TEMP ("wearable_public_demo_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
python scripts/generate_public_demo.py --output-root $OutDir
python scripts/clean_synthetic_demo.py --output-dir (Join-Path $OutDir "cleaning_demo")
python -m unittest -v tests/test_public_demo.py tests/test_clean_synthetic_demo.py
python scripts/verify_public_excel_demo.py --candidate-root .
python -m unittest -v tests/test_verify_public_excel_demo.py
```

Omitting `--output-root` writes generated CSVs, charts, and Markdown notes directly to `data/sample/` and `outputs_public/` in the repository root (it does **not** rebuild the `.xlsx` file).

### 3. Optional Full Excel Rebuild (External Node.js + `@oai/artifact-tool` Required)

Only if you have Node.js and an externally resolvable `@oai/artifact-tool` package available:

```bash
# macOS / Linux:
python scripts/generate_public_demo.py --output-root "$OUT_DIR"
node scripts/generate_public_excel_demo.mjs "$OUT_DIR"
python scripts/verify_public_excel_demo.py --candidate-root "$OUT_DIR"
```

```powershell
# Windows PowerShell:
python scripts/generate_public_demo.py --output-root $OutDir
node scripts/generate_public_excel_demo.mjs $OutDir
python scripts/verify_public_excel_demo.py --candidate-root $OutDir
```

---

## Synthetic Workflow & Package Structure

| Stage | Script | Output |
| :--- | :--- | :--- |
| **1. Synthetic Cleaning Mini-Case (3-Day)** | `scripts/clean_synthetic_demo.py` | `outputs_public/cleaning_demo/cleaned_activity_log.csv`, `cleaned_daily_summary.csv`, and `cleaning_quality_summary.md` from `data/cleaning_demo/synthetic_raw_activity_log.csv` |
| **2. Synthetic Summary & Charts (60-Day)** | `scripts/generate_public_demo.py` | 4 reconciled CSVs in `data/sample/`, `data/sample/README.md`, 2 Matplotlib PNGs in `outputs_public/figures/`, `outputs_public/reports/portfolio_public_report.md`, and `outputs_public/excel/README.md` |
| **3. Optional Typed Excel Build** | `scripts/generate_public_excel_demo.mjs` | `outputs_public/excel/synthetic_health_analytics_summary.xlsx` (requires Node.js + external `@oai/artifact-tool`) |
| **4. Read-Only Excel Regression Check** | `scripts/verify_public_excel_demo.py` | Validates fixed schemas, exact integer/float/date/boolean/text cell types, zero time components on dates, 60-day/9-week/2-month rules, reconciliation totals, native Excel error cells, and configured path/source patterns |
| **5. Isolated Automated Tests** | `tests/test_clean_synthetic_demo.py`, `tests/test_public_demo.py`, `tests/test_verify_public_excel_demo.py` | Verifies cleaning rules, repeatability, boundary rules, privacy pattern masking, and negative failure cases |

```text
wearable-health-analytics-public/
├── data/
│   ├── cleaning_demo/
│   │   └── synthetic_raw_activity_log.csv
│   └── sample/
│       ├── README.md
│       ├── synthetic_daily_summary.csv
│       ├── synthetic_monthly_summary.csv
│       ├── synthetic_weekly_summary.csv
│       └── synthetic_workout_summary.csv
├── outputs_public/
│   ├── cleaning_demo/
│   │   ├── cleaned_activity_log.csv
│   │   ├── cleaned_daily_summary.csv
│   │   └── cleaning_quality_summary.md
│   ├── excel/
│   │   ├── README.md
│   │   └── synthetic_health_analytics_summary.xlsx
│   ├── figures/
│   │   ├── synthetic_daily_active_energy.png
│   │   └── synthetic_workout_distribution.png
│   └── reports/
│       └── portfolio_public_report.md
├── scripts/
│   ├── clean_synthetic_demo.py
│   ├── generate_public_demo.py
│   ├── generate_public_excel_demo.mjs
│   └── verify_public_excel_demo.py
├── tests/
│   ├── test_clean_synthetic_demo.py
│   ├── test_public_demo.py
│   └── test_verify_public_excel_demo.py
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Verification Scope & Limitations

- **Verified locally using pre-existing local Python environments:**
  - `tests/test_clean_synthetic_demo.py` (4/4 tests passed), `tests/test_public_demo.py` (7/7 tests passed), and `tests/test_verify_public_excel_demo.py` (8/8 positive/negative tests passed).
  - Read-only `scripts/verify_public_excel_demo.py --candidate-root .` passed (`41,422` kcal, `52` workouts, `3,100` min; 0 native Excel error cells; checked cell text matched 0 configured path/source patterns).
  - External isolated regeneration via `scripts/generate_public_demo.py` matched the 9 included CSV/PNG/Markdown outputs with zero byte differences.
  - Read-only workbook and PNG metadata checks confirmed no `docProps/*.xml` author/company entries, no external links/comments/hidden sheets/rows/columns/formulas, and no PNG EXIF data (only standard `Matplotlib version3.11.0` software tag).
- **Not verified in this snapshot:**
  - Fresh dependency installation via `pip install -r requirements.txt` in a clean virtual environment.
  - Standalone Node.js Excel rebuild from a clean external clone without pre-existing `@oai/artifact-tool`.
  - Interactive opening in desktop Microsoft Excel / LibreOffice Calc and GitHub web rendering preview.
- **Scoped privacy & verifier boundary notes:**
  - The configured regex checks inspect only string cell values and generated public text files for configured path/source patterns; they are **not** a comprehensive privacy audit and do not constitute formal online publication clearance.
  - Extreme-length pure-digit inputs exceeding Python's `int` string-digit limit can pass the integer regex and raise `ValueError` during `int()` conversion (a known non-blocking CLI sanitization boundary).

---

## Privacy-First Design & Non-Clinical Disclaimer

- **Synthetic-Only Public Package:** This package contains deterministic synthetic data and public demonstration assets only. It includes no real wearable exports, GPX routes, ECG files, names, addresses, device identifiers, row-level personal records, body-composition measurements, or health diagnoses.
- **Non-Clinical Disclaimer:** This project is strictly a data analytics engineering portfolio demonstration. Nothing in this repository constitutes medical advice, clinical diagnosis, treatment guidance, or health risk assessment.
