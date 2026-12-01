"""Clean a standalone fictional activity log CSV and output quality summaries."""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

VALID_RANGES: dict[str, tuple[float, float | None]] = {
    "active_energy_kcal": (0.0, 10000.0),
    "heart_rate_bpm": (25.0, 240.0),
    "step_count": (0.0, None),
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Clean the fictional raw activity CSV into cleaned CSV, daily summary, and quality report."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=repo_root / "data" / "cleaning_demo" / "synthetic_raw_activity_log.csv",
        help="Path to the fictional raw activity CSV.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_root / "outputs_public" / "cleaning_demo",
        help="Directory where cleaned outputs are written.",
    )
    return parser.parse_args(argv)


def parse_utc_timestamp(raw_ts: str) -> datetime | None:
    text = raw_ts.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def clean_numeric(raw_val: str, min_val: float, max_val: float | None) -> tuple[int | None, str]:
    """Return (cleaned_int_or_None, status) where status is 'valid', 'missing', or 'outlier'."""
    text = raw_val.strip()
    if text == "":
        return None, "missing"
    try:
        num = float(text)
    except ValueError:
        return None, "outlier"
    if not math.isfinite(num) or num < min_val or (max_val is not None and num > max_val):
        return None, "outlier"
    return int(round(num)) if num.is_integer() else int(num), "valid"


def clean_activity_log(input_csv: Path, output_dir: Path) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    with input_csv.open("r", encoding="utf-8", newline="") as handle:
        raw_rows = list(csv.DictReader(handle))

    raw_count = len(raw_rows)
    seen_rows: set[tuple[str, str, str, str, str]] = set()
    dedup_rows: list[dict[str, str]] = []
    exact_duplicates_dropped = 0

    for row in raw_rows:
        key = (
            row["record_id"].strip(),
            row["timestamp"].strip(),
            row["active_energy_kcal"].strip(),
            row["heart_rate_bpm"].strip(),
            row["step_count"].strip(),
        )
        if key in seen_rows:
            exact_duplicates_dropped += 1
            continue
        seen_rows.add(key)
        dedup_rows.append(row)

    invalid_timestamps_dropped = 0
    cleaned_rows: list[dict[str, object]] = []
    missing_counts = {col: 0 for col in VALID_RANGES}
    outlier_counts = {col: 0 for col in VALID_RANGES}

    for row in dedup_rows:
        dt_utc = parse_utc_timestamp(row["timestamp"])
        if dt_utc is None:
            invalid_timestamps_dropped += 1
            continue

        cleaned_entry: dict[str, object] = {
            "record_id": row["record_id"].strip(),
            "timestamp_utc": dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "utc_date": dt_utc.date().isoformat(),
        }
        for col, (min_v, max_v) in VALID_RANGES.items():
            val, status = clean_numeric(row[col], min_v, max_v)
            if status == "missing":
                missing_counts[col] += 1
            elif status == "outlier":
                outlier_counts[col] += 1
            cleaned_entry[col] = val
        cleaned_rows.append(cleaned_entry)

    cleaned_rows.sort(key=lambda r: (str(r["timestamp_utc"]), str(r["record_id"])))

    cleaned_csv_path = output_dir / "cleaned_activity_log.csv"
    with cleaned_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["record_id", "timestamp_utc", "utc_date", "active_energy_kcal", "heart_rate_bpm", "step_count"])
        for r in cleaned_rows:
            writer.writerow(
                [
                    r["record_id"],
                    r["timestamp_utc"],
                    r["utc_date"],
                    "" if r["active_energy_kcal"] is None else r["active_energy_kcal"],
                    "" if r["heart_rate_bpm"] is None else r["heart_rate_bpm"],
                    "" if r["step_count"] is None else r["step_count"],
                ]
            )

    by_date: dict[str, list[dict[str, object]]] = defaultdict(list)
    for r in cleaned_rows:
        by_date[str(r["utc_date"])].append(r)

    daily_rows: list[list[object]] = []
    for utc_date in sorted(by_date):
        rows = by_date[utc_date]
        energies = [int(r["active_energy_kcal"]) for r in rows if r["active_energy_kcal"] is not None]  # type: ignore[arg-type]
        hrs = [int(r["heart_rate_bpm"]) for r in rows if r["heart_rate_bpm"] is not None]  # type: ignore[arg-type]
        steps = [int(r["step_count"]) for r in rows if r["step_count"] is not None]  # type: ignore[arg-type]

        daily_rows.append(
            [
                utc_date,
                len(rows),
                sum(energies) if energies else "",
                f"{sum(hrs) / len(hrs):.1f}" if hrs else "",
                sum(steps) if steps else "",
                sum(1 for r in rows if r["active_energy_kcal"] is None),
                sum(1 for r in rows if r["heart_rate_bpm"] is None),
                sum(1 for r in rows if r["step_count"] is None),
            ]
        )

    daily_csv_path = output_dir / "cleaned_daily_summary.csv"
    with daily_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "date",
                "valid_record_count",
                "total_active_energy_kcal",
                "mean_heart_rate_bpm",
                "total_step_count",
                "missing_energy_records",
                "missing_heart_rate_records",
                "missing_step_records",
            ]
        )
        writer.writerows(daily_rows)

    total_outliers = sum(outlier_counts.values())
    total_missing = sum(missing_counts.values())
    summary_md_path = output_dir / "cleaning_quality_summary.md"
    summary_md_path.write_text(
        (
            "# Synthetic Data Cleaning Quality Summary\n\n"
            "Independent 3-day fictional activity-log cleaning demonstration (`2024-03-01` through `2024-03-03` UTC). "
            "This mini-case is separate from the 60-day (`2024-01-01`–`2024-02-29`) portfolio summary dataset.\n\n"
            "## Row & Value Audit\n\n"
            "| Metric | Count |\n"
            "| :--- | ---: |\n"
            f"| Raw input rows | {raw_count} |\n"
            f"| Exact duplicate rows removed | {exact_duplicates_dropped} |\n"
            f"| Invalid / unparseable timestamps removed | {invalid_timestamps_dropped} |\n"
            f"| Cleaned valid rows retained | {len(cleaned_rows)} |\n"
            f"| Outliers nulled to missing (`active_energy_kcal`: {outlier_counts['active_energy_kcal']}, "
            f"`heart_rate_bpm`: {outlier_counts['heart_rate_bpm']}, `step_count`: {outlier_counts['step_count']}) | {total_outliers} |\n"
            f"| Genuine missing cells preserved (`active_energy_kcal`: {missing_counts['active_energy_kcal']}, "
            f"`heart_rate_bpm`: {missing_counts['heart_rate_bpm']}, `step_count`: {missing_counts['step_count']}) | {total_missing} |\n"
            f"| Daily UTC summary rows | {len(daily_rows)} |\n\n"
            "## Cleaning Rules & Missing-Value Policy\n\n"
            "- **Exact duplicates removed:** Identical duplicate rows (`R001`, `R005`) are dropped while keeping the first occurrence.\n"
            "- **UTC normalization & invalid timestamp drop:** Timezone-aware timestamps are converted to UTC (crossing midnight where applicable, e.g., `2024-03-01T21:30:00-05:00` -> `2024-03-02T02:30:00Z`), and invalid dates/strings (`2024-02-30T10:00:00Z`, `not-a-timestamp`) are dropped.\n"
            "- **Outlier nulling without losing valid sibling fields:** Out-of-range metrics (`heart_rate_bpm` `< 25` or `> 240`, `active_energy_kcal` `< 0` or `> 10,000`, `step_count` `< 0`) are set to empty rather than dropping valid columns in the same row.\n"
            "- **Why missing values are never filled with zero:** Filling missing or nulled heart-rate readings with `0` creates physiologically impossible `0 bpm` values and pulls down daily averages. When `2024-03-03` has zero valid heart-rate readings after preserving genuine missing cells and nulling `295 bpm`, `mean_heart_rate_bpm` stays empty rather than reporting `0.0`.\n"
        ),
        encoding="utf-8",
        newline="\n",
    )

    return {
        "raw_rows": raw_count,
        "exact_duplicates_dropped": exact_duplicates_dropped,
        "invalid_timestamps_dropped": invalid_timestamps_dropped,
        "cleaned_rows": len(cleaned_rows),
        "outlier_counts": outlier_counts,
        "missing_counts": missing_counts,
        "daily_rows": len(daily_rows),
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    stats = clean_activity_log(args.input.resolve(), args.output_dir.resolve())
    print(
        f"cleaning demo complete: {stats['raw_rows']} raw -> {stats['cleaned_rows']} cleaned "
        f"({stats['exact_duplicates_dropped']} duplicates, {stats['invalid_timestamps_dropped']} invalid timestamps)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
