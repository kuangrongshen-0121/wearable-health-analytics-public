# Wearable Health Analytics — Synthetic Data Portfolio

[![tests](https://github.com/kuangrongshen-0121/wearable-health-analytics-public/actions/workflows/tests.yml/badge.svg)](https://github.com/kuangrongshen-0121/wearable-health-analytics-public/actions/workflows/tests.yml)

Two reproducible case studies using **fully synthetic** wearable data: cleaning a messy activity log, and reconciling and reporting a separate summary dataset through charts, a typed Excel workbook, and a short report.

## At a Glance (30 seconds)

| What I did | Evidence (click to open) |
| :--- | :--- |
| **Cleaned** a messy 16-row activity log: duplicates, timezone shifts, invalid dates, sensor outliers, missing values | [Before](data/cleaning_demo/synthetic_raw_activity_log.csv) → [After](outputs_public/cleaning_demo/cleaned_activity_log.csv) · [Quality summary](outputs_public/cleaning_demo/cleaning_quality_summary.md) |
| **Reconciled** daily, weekly, and monthly totals so every table agrees (41,422 kcal · 52 workouts · 3,100 min) | [Report](outputs_public/reports/portfolio_public_report.md) |
| **Presented** results as charts and an 8-sheet Excel workbook with a data dictionary | [Charts](outputs_public/figures/) · [Excel](outputs_public/excel/synthetic_health_analytics_summary.xlsx) |
| **Tested** cleaning rules, period boundaries, and workbook schema with 19 automated tests | [tests/](tests/) |

**Tools:** Python · Matplotlib · openpyxl · unittest · Excel
**Data:** 100% synthetic and deterministic. No real personal or health data. Not medical advice.

---

## Data Cleaning Case

> **Separate Dataset Notice:** Independent 3-day synthetic mini-case (`2024-03-01`–`2024-03-03` UTC) in [`data/cleaning_demo/synthetic_raw_activity_log.csv`](data/cleaning_demo/synthetic_raw_activity_log.csv). Separate from the 60-day (`2024-01-01`–`2024-02-29`) summary dataset below.

[`scripts/clean_synthetic_demo.py`](scripts/clean_synthetic_demo.py) (Python stdlib) removes duplicates, normalizes timestamps to UTC, drops invalid dates, nulls sensor outliers without discarding valid sibling fields, and preserves genuine missing values as blank (`""`).

### Before vs. After Cleaning Summary

| Metric | Raw Input | Cleaned Output | Rule Applied |
| :--- | ---: | ---: | :--- |
| **Total rows** | 16 | 12 | Dropped 2 exact duplicates (`R001`, `R005`) and 2 invalid timestamps (`2024-02-30`, `not-a-timestamp`) |
| **Daily UTC summary rows** | — | 3 | Aggregated by UTC date (`2024-03-01` to `2024-03-03`), including `-05:00` → UTC midnight crossover |
| **Outliers nulled to empty** | 6 | 0 | `heart_rate_bpm` outside `[25, 240]` (3), `active_energy_kcal` outside `[0, 10000]` (2), `step_count < 0` (1) |
| **Missing cells preserved** | 4 | 4 (+6 nulled) | Genuine missing cells stay empty (`""`), never imputed with `0` |

### Record-Level Before & After Examples

| Record | Raw Input | Action Taken | Cleaned Output |
| :--- | :--- | :--- | :--- |
| `R001` (duplicate) | `2024-03-01T08:00:00Z`, `210 kcal`, `74 bpm`, `3200` (×2) | Exact duplicate removed | 1st row kept; 2nd dropped |
| `R005` (timezone) | `2024-03-01T21:30:00-05:00`, `160 kcal`, `76 bpm`, `1800` (×2) | Duplicate dropped + UTC shift | `2024-03-02T02:30:00Z` (`utc_date = 2024-03-02`) |
| `R009` / `R010` | `2024-02-30T10:00:00Z` / `not-a-timestamp` | Invalid timestamp rejected | Entire rows dropped |
| `R004` / `R006` | `HR = 310 bpm` / `HR = 12 bpm` | Out-of-range HR nulled | `heart_rate_bpm = ""` (energy & steps kept) |
| `R007` / `R008` | `energy = -45 kcal` / `15000 kcal` | Out-of-range energy nulled | `active_energy_kcal = ""` (HR & steps kept) |
| `R012`–`R014` (`03-03`) | `steps = -300`, `HR = 295`, 2 missing HRs | `steps` & `HR` nulled; missing kept | `2024-03-03` daily `mean_heart_rate_bpm = ""` (not `0.0`) |

**Why missing values are never treated as zero:** Filling missing or nulled heart-rate readings as `0` invents impossible `0 bpm` values and pulls down daily averages (`2024-03-03` stays blank instead of `0.0`). Filling missing energy as `0 kcal` conflates sensor dropout with inactivity.

- **Cleaning files:** [`synthetic_raw_activity_log.csv`](data/cleaning_demo/synthetic_raw_activity_log.csv) · [`clean_synthetic_demo.py`](scripts/clean_synthetic_demo.py) · [`cleaned_activity_log.csv`](outputs_public/cleaning_demo/cleaned_activity_log.csv) · [`cleaned_daily_summary.csv`](outputs_public/cleaning_demo/cleaned_daily_summary.csv) · [`cleaning_quality_summary.md`](outputs_public/cleaning_demo/cleaning_quality_summary.md)

---

## Reconciliation

Across the **60** consecutive valid calendar days (`2024-01-01`–`2024-02-29`, leap year), daily, Monday–Sunday weekly (8 full weeks + 4-day trailing partial `Synthetic Week 9` with `is_partial_period=True`), and calendar-month (`2024-01` 31d, `2024-02` 29d) active energy totals all aggregate from one daily base to **41,422 kcal**. Workout-type, weekly, and monthly workout totals all aggregate from one deterministic workout schedule to **52 sessions** and **3,100 min**; individual workout session rows are not published separately, so per-period breakdowns by workout type are not derivable from the summary CSVs alone.

---

## Visual & Excel Outputs

### Daily Active Energy Trend *(Synthetic Demo)*

![Synthetic Daily Active Energy Trend (Synthetic Demo)](outputs_public/figures/synthetic_daily_active_energy.png)

*Figure 1 (Synthetic Demo): 60-day fictional daily active energy series (`2024-01-01`–`2024-02-29`, leap year) from `data/sample/synthetic_daily_summary.csv`.*

### Workout Type Distribution *(Synthetic Demo)*

![Synthetic Workout Type Distribution (Synthetic Demo)](outputs_public/figures/synthetic_workout_distribution.png)

*Figure 2 (Synthetic Demo): Fictional workout frequency across four activity categories (`52` sessions) from `data/sample/synthetic_workout_summary.csv`.*

### Excel Workbook *(Synthetic Demo)*

![Excel workbook — Synthetic Weekly Summary sheet (Synthetic Demo)](docs/excel_preview_weekly.png)

*Figure 3 (Synthetic Demo): Weekly summary sheet. `Synthetic Week 9` is flagged as a 4-day partial week (`is_partial_period = TRUE`) so it is not misread as an activity drop.*

[Download the workbook](outputs_public/excel/synthetic_health_analytics_summary.xlsx) — 8 sheets: README · Daily · Weekly · Monthly · Workout Summary · Data Dictionary · Privacy Notes · Limitations

---

## Sample Findings (Synthetic)

1. **Workout frequency vs. duration:** Across **52** synthetic workouts (**3,100 min**), **Walking** leads in count (**23/52**, **44.2%**) and total duration (**1,200 min**, **38.7%**, **52.2 min/session**), whereas **Badminton** has the fewest sessions (**7/52**, **13.5%**) yet the longest average (**85.0 min/session**; **595 min**, **19.2%**), vs. **Strength Training** (**13**, **785 min**, **25.3%**, **60.4 min/session**) and **Cycling** (**9**, **520 min**, **16.8%**, **57.8 min/session**).
2. **Cyclical energy & partial-week boundaries:** Across **60** days (`2024-01-01`–`2024-02-29`), daily active energy averages **690.4 kcal/day** (**493** on `2024-01-27` to **839** on `2024-02-15`, **41,422 kcal** total); **8** full Monday–Sunday weeks average **4,865.0 kcal/week** (**3,817**–**5,561**), while trailing 4-day `Synthetic Week 9` (`2024-02-26`–`2024-02-29`, `is_partial_period=True`) totals **2,502 kcal**. Complete months: `2024-01` (**21,056 kcal**, **27** workouts, **1,630 min**) and `2024-02` (**20,366 kcal**, **25** workouts, **1,470 min**).

---

## Key Artifacts

| Category | File | Description |
| :--- | :--- | :--- |
| **Cleaning Input** | [`synthetic_raw_activity_log.csv`](data/cleaning_demo/synthetic_raw_activity_log.csv) | 16-row fictional dirty log (`2024-03-01`–`03-03`) |
| **Cleaning Outputs** | [`cleaned_activity_log.csv`](outputs_public/cleaning_demo/cleaned_activity_log.csv) | 12 cleaned UTC rows + [`cleaned_daily_summary.csv`](outputs_public/cleaning_demo/cleaned_daily_summary.csv) & [`cleaning_quality_summary.md`](outputs_public/cleaning_demo/cleaning_quality_summary.md) |
| **Synthetic Data** | [`synthetic_daily_summary.csv`](data/sample/synthetic_daily_summary.csv) | 60-day daily series (`2024-01-01`–`2024-02-29`) |
| **Synthetic Data** | [`synthetic_weekly_summary.csv`](data/sample/synthetic_weekly_summary.csv) | 9-row Monday–Sunday weekly rollup (`Week 9` 4-day partial) |
| **Synthetic Data** | [`synthetic_monthly_summary.csv`](data/sample/synthetic_monthly_summary.csv) | 2-row calendar-month rollup (`2024-01` 31d, `2024-02` 29d) |
| **Synthetic Data** | [`synthetic_workout_summary.csv`](data/sample/synthetic_workout_summary.csv) | 4-row workout count and duration summary (`52` workouts, `3,100 min`) |
| **Public Charts** | [`synthetic_daily_active_energy.png`](outputs_public/figures/synthetic_daily_active_energy.png) | Daily energy chart + [`synthetic_workout_distribution.png`](outputs_public/figures/synthetic_workout_distribution.png) |
| **Excel Demo** | [`synthetic_health_analytics_summary.xlsx`](outputs_public/excel/synthetic_health_analytics_summary.xlsx) | 8-sheet typed synthetic workbook |
| **Public Report** | [`portfolio_public_report.md`](outputs_public/reports/portfolio_public_report.md) | Synthetic summary note reconciled with `data/sample/` |

---

## Quickstart

Requires **Python 3.10+** (`requirements.txt`: `matplotlib>=3.8`, `openpyxl>=3.1`). Run outputs go to an external temp folder so the repository stays clean.

**macOS / Linux (`bash` / `zsh`):**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
OUT_DIR=$(mktemp -d "${TMPDIR:-/tmp}/wearable_public_demo.XXXXXX")
python scripts/generate_public_demo.py --output-root "$OUT_DIR"
python scripts/clean_synthetic_demo.py --output-dir "$OUT_DIR/cleaning_demo"
python -m unittest -v tests/test_clean_synthetic_demo.py tests/test_public_demo.py tests/test_verify_public_excel_demo.py
python scripts/verify_public_excel_demo.py --candidate-root .
```

**Windows (`PowerShell`):**

```powershell
py -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
$OutDir = Join-Path $env:TEMP ("wearable_public_demo_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
python scripts/generate_public_demo.py --output-root $OutDir
python scripts/clean_synthetic_demo.py --output-dir (Join-Path $OutDir "cleaning_demo")
python -m unittest -v tests/test_clean_synthetic_demo.py tests/test_public_demo.py tests/test_verify_public_excel_demo.py
python scripts/verify_public_excel_demo.py --candidate-root .
```

---

## Project Structure

| Stage | Script | Output |
| :--- | :--- | :--- |
| **1. Cleaning Mini-Case** | `scripts/clean_synthetic_demo.py` | `outputs_public/cleaning_demo/` (3 files) |
| **2. Summary & Charts** | `scripts/generate_public_demo.py` | 4 CSVs in `data/sample/`, 2 PNGs, Markdown report |
| **3. Optional Excel Build** | `scripts/generate_public_excel_demo.mjs` | Optional Excel build (see Appendix) |
| **4. Excel Verifier** | `scripts/verify_public_excel_demo.py` | Schema, cell types, date/period, reconciliation & error checks |
| **5. Automated Tests** | `tests/` | 19 tests across cleaning, demo generation, and Excel verification |

```text
wearable-health-analytics-public/
├── .github/workflows/tests.yml
├── docs/excel_preview_weekly.png
├── data/
│   ├── cleaning_demo/synthetic_raw_activity_log.csv
│   └── sample/{README.md,synthetic_*_summary.csv}
├── outputs_public/
│   ├── cleaning_demo/{cleaned_activity_log.csv,cleaned_daily_summary.csv,cleaning_quality_summary.md}
│   ├── excel/{README.md,synthetic_health_analytics_summary.xlsx}
│   ├── figures/{synthetic_daily_active_energy.png,synthetic_workout_distribution.png}
│   └── reports/portfolio_public_report.md
├── scripts/{clean_synthetic_demo.py,generate_public_demo.py,generate_public_excel_demo.mjs,verify_public_excel_demo.py}
├── tests/{test_clean_synthetic_demo.py,test_public_demo.py,test_verify_public_excel_demo.py}
├── .gitattributes
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Testing & Verification

- Tests run automatically on every push ([GitHub Actions](.github/workflows/tests.yml)): **19** automated tests (`4 + 7 + 8`) plus `verify_public_excel_demo.py --candidate-root .` covering cleaning rules, period boundaries, repeatability, and Excel schema checks.
- Automated checks scan public outputs for local paths and identifiers; all data is synthetic by design.
- Workbook and images contain no author metadata, hidden sheets, formulas, or EXIF data.
- **Known limitations:** Optional Excel rebuilding requires an internal spreadsheet tool (see Appendix).

---

## Privacy & Non-Clinical Disclaimer

- **Synthetic-Only Public Package:** Deterministic synthetic data only—no real wearable exports, GPX routes, ECG files, names, addresses, device identifiers, row-level personal records, body-composition values, or diagnoses.
- **Non-Clinical Disclaimer:** Strictly a data analytics portfolio demonstration; not medical advice, diagnosis, or risk assessment.

---

## Appendix: Optional Excel Rebuild

The workbook was built with an internal spreadsheet tool (`artifact-tool`). Rebuilding it is optional; the included workbook can be opened and verified with Python alone (`scripts/verify_public_excel_demo.py`). If you have Node.js and that package available:

```bash
# macOS / Linux:
node scripts/generate_public_excel_demo.mjs "$OUT_DIR" && python scripts/verify_public_excel_demo.py --candidate-root "$OUT_DIR"
```

```powershell
# Windows PowerShell:
node scripts/generate_public_excel_demo.mjs $OutDir; python scripts/verify_public_excel_demo.py --candidate-root $OutDir
```
