"""Create deterministic synthetic data and public-only portfolio artifacts."""

from __future__ import annotations

import argparse
import calendar
import csv
import math
import os
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "wearable_health_mpl"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


START_DATE = date(2024, 1, 1)
END_DATE = date(2024, 2, 29)  # 2024 leap year: 31 days (Jan) + 29 days (Feb) = 60 valid days


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic sample CSVs, charts, and Markdown notes."
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Root directory where data/sample/ and outputs_public/ are written.",
    )
    return parser.parse_args(argv)


def build_synthetic_daily_records(start_date: date, end_date: date) -> list[dict[str, object]]:
    """Generate a continuous, valid calendar-date synthetic daily series."""
    total_days = (end_date - start_date).days + 1
    records: list[dict[str, object]] = []
    for idx in range(1, total_days + 1):
        current_date = start_date + timedelta(days=idx - 1)
        energy = 620 + int(140 * math.sin(idx / 6) + ((idx * 37) % 90))
        records.append(
            {
                "date_obj": current_date,
                "date": current_date.isoformat(),
                "active_energy_kcal": energy,
                "heart_rate_bpm": 72 + (idx % 11),
                "step_count": 8000 + (idx * 113) % 4200,
                "walking_running_distance_km": round(5.2 + (idx % 7) * 0.3, 1),
            }
        )
    return records


def build_synthetic_workout_sessions(start_date: date, end_date: date) -> list[dict[str, object]]:
    """Generate a deterministic fictional workout schedule over the exact daily window."""
    sessions: list[dict[str, object]] = []
    total_days = (end_date - start_date).days + 1
    for offset in range(total_days):
        day = start_date + timedelta(days=offset)
        week_num = (offset // 7) + 1
        weekday = day.weekday()
        if weekday == 0:
            workout_type, duration = "Strength Training", 55 + (week_num % 2) * 10
        elif weekday == 1:
            workout_type, duration = "Walking", 45 + (week_num % 3) * 5
        elif weekday == 2:
            workout_type, duration = ("Cycling", 60) if week_num % 2 == 1 else ("Badminton", 85)
        elif weekday == 3:
            workout_type, duration = "Walking", 50 + (week_num % 2) * 5
        elif weekday == 4:
            workout_type, duration = ("Strength Training", 60) if week_num % 2 == 1 else ("Cycling", 55)
        elif weekday == 5:
            workout_type, duration = ("Badminton", 85) if week_num % 3 == 1 else ("Walking", 55)
        else:
            continue
        sessions.append(
            {
                "date_obj": day,
                "date": day.isoformat(),
                "workout_type": workout_type,
                "duration_min": duration,
            }
        )
    return sessions


def aggregate_weekly(
    daily_records: list[dict[str, object]],
    workout_sessions: list[dict[str, object]],
) -> list[list[object]]:
    """Aggregate daily energy and workouts into Monday-Sunday calendar weeks."""
    daily_by_week: dict[date, list[dict[str, object]]] = defaultdict(list)
    for row in daily_records:
        day: date = row["date_obj"]  # type: ignore[assignment]
        week_start = day - timedelta(days=day.weekday())
        daily_by_week[week_start].append(row)

    workouts_by_week: dict[date, list[dict[str, object]]] = defaultdict(list)
    for session in workout_sessions:
        day: date = session["date_obj"]  # type: ignore[assignment]
        week_start = day - timedelta(days=day.weekday())
        workouts_by_week[week_start].append(session)

    rows: list[list[object]] = []
    for idx, week_start in enumerate(sorted(daily_by_week), start=1):
        week_days = daily_by_week[week_start]
        week_end = max(r["date_obj"] for r in week_days)  # type: ignore[type-var]
        days_in_period = len(week_days)
        is_partial = days_in_period < 7
        week_energy = sum(int(r["active_energy_kcal"]) for r in week_days)
        week_workouts = workouts_by_week.get(week_start, [])
        rows.append(
            [
                f"Synthetic Week {idx}",
                week_start.isoformat(),
                week_end.isoformat(),
                days_in_period,
                str(is_partial),
                week_energy,
                len(week_workouts),
                sum(int(s["duration_min"]) for s in week_workouts),
            ]
        )
    return rows


def aggregate_monthly(
    daily_records: list[dict[str, object]],
    workout_sessions: list[dict[str, object]],
) -> list[list[object]]:
    """Aggregate daily energy and workouts into calendar months."""
    daily_by_month: dict[tuple[int, int], list[dict[str, object]]] = defaultdict(list)
    for row in daily_records:
        day: date = row["date_obj"]  # type: ignore[assignment]
        daily_by_month[(day.year, day.month)].append(row)

    workouts_by_month: dict[tuple[int, int], list[dict[str, object]]] = defaultdict(list)
    for session in workout_sessions:
        day: date = session["date_obj"]  # type: ignore[assignment]
        workouts_by_month[(day.year, day.month)].append(session)

    rows: list[list[object]] = []
    for year, month in sorted(daily_by_month):
        month_days = daily_by_month[(year, month)]
        month_start = min(r["date_obj"] for r in month_days)  # type: ignore[type-var]
        month_end = max(r["date_obj"] for r in month_days)  # type: ignore[type-var]
        days_in_period = len(month_days)
        expected_days = calendar.monthrange(year, month)[1]
        is_partial = days_in_period < expected_days
        month_energy = sum(int(r["active_energy_kcal"]) for r in month_days)
        month_workouts = workouts_by_month.get((year, month), [])
        rows.append(
            [
                f"{year:04d}-{month:02d}",
                month_start.isoformat(),
                month_end.isoformat(),
                days_in_period,
                str(is_partial),
                month_energy,
                len(month_workouts),
                sum(int(s["duration_min"]) for s in month_workouts),
            ]
        )
    return rows


def aggregate_workouts_by_type(workout_sessions: list[dict[str, object]]) -> list[list[object]]:
    """Aggregate workout counts and total durations by workout type."""
    counts: dict[str, int] = defaultdict(int)
    durations: dict[str, int] = defaultdict(int)
    for session in workout_sessions:
        workout_type = str(session["workout_type"])
        counts[workout_type] += 1
        durations[workout_type] += int(session["duration_min"])

    ordered_types = sorted(counts, key=lambda name: (-counts[name], name))
    return [[name, counts[name], durations[name]] for name in ordered_types]


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def render_charts(
    daily_records: list[dict[str, object]],
    workout_rows: list[list[object]],
    figures_dir: Path,
) -> None:
    plt.style.use("default")
    dates = [str(r["date"]) for r in daily_records]
    energies = [int(r["active_energy_kcal"]) for r in daily_records]

    plt.figure(figsize=(10, 4))
    plt.plot(dates, energies, color="#2563EB")
    plt.title("Synthetic Daily Active Energy Trend (2024-01-01 to 2024-02-29)")
    plt.xlabel("Synthetic calendar date")
    plt.ylabel("kcal")
    plt.xticks(dates[::10], rotation=30)
    plt.tight_layout()
    plt.savefig(figures_dir / "synthetic_daily_active_energy.png", dpi=180, metadata={})
    plt.close()

    plt.figure(figsize=(7, 4))
    plt.bar([str(r[0]) for r in workout_rows], [int(r[1]) for r in workout_rows], color="#D97706")
    plt.title("Synthetic Workout Type Distribution (Synthetic Demo)")
    plt.ylabel("Recorded workouts")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(figures_dir / "synthetic_workout_distribution.png", dpi=180, metadata={})
    plt.close()


def generate_public_demo(output_root: Path) -> None:
    sample_dir = output_root / "data" / "sample"
    public_dir = output_root / "outputs_public"
    figures_dir = public_dir / "figures"
    reports_dir = public_dir / "reports"
    excel_dir = public_dir / "excel"

    for directory in (sample_dir, figures_dir, reports_dir, excel_dir):
        directory.mkdir(parents=True, exist_ok=True)

    daily_records = build_synthetic_daily_records(START_DATE, END_DATE)
    workout_sessions = build_synthetic_workout_sessions(START_DATE, END_DATE)

    daily_rows = [
        [
            r["date"],
            r["active_energy_kcal"],
            r["heart_rate_bpm"],
            r["step_count"],
            r["walking_running_distance_km"],
        ]
        for r in daily_records
    ]
    weekly_rows = aggregate_weekly(daily_records, workout_sessions)
    monthly_rows = aggregate_monthly(daily_records, workout_sessions)
    workout_rows = aggregate_workouts_by_type(workout_sessions)

    write_csv(
        sample_dir / "synthetic_daily_summary.csv",
        ["date", "active_energy_kcal", "heart_rate_bpm", "step_count", "walking_running_distance_km"],
        daily_rows,
    )
    write_csv(
        sample_dir / "synthetic_weekly_summary.csv",
        [
            "week",
            "week_start",
            "week_end",
            "days_in_period",
            "is_partial_period",
            "weekly_active_energy",
            "weekly_workout_count",
            "weekly_workout_duration_min",
        ],
        weekly_rows,
    )
    write_csv(
        sample_dir / "synthetic_monthly_summary.csv",
        [
            "month",
            "month_start",
            "month_end",
            "days_in_period",
            "is_partial_period",
            "monthly_active_energy",
            "monthly_workout_count",
            "monthly_workout_duration_min",
        ],
        monthly_rows,
    )
    write_csv(
        sample_dir / "synthetic_workout_summary.csv",
        ["workout_type", "workout_count", "total_duration_min"],
        workout_rows,
    )

    total_energy = sum(int(r["active_energy_kcal"]) for r in daily_records)
    total_workouts = sum(int(r[1]) for r in workout_rows)
    total_duration = sum(int(r[2]) for r in workout_rows)

    (sample_dir / "README.md").write_text(
        (
            "# Synthetic Sample Data\n\n"
            "Deterministic fictional data generated for public demos over 60 consecutive valid calendar days "
            "(2024-01-01 through 2024-02-29, leap year). It is not derived from any Apple Health record and "
            "contains no identity, route, real body-composition, device, or diagnosis data.\n\n"
            "## Period Definitions & Cross-Table Reconciliation\n\n"
            "- **Weekly boundaries:** Monday-Sunday calendar weeks (`week_start` to `week_end`). "
            "`Synthetic Week 9` (2024-02-26 to 2024-02-29) covers 4 days and is marked `is_partial_period=True`.\n"
            "- **Monthly boundaries:** Full calendar months (`2024-01`: 31 days; `2024-02`: 29 days).\n"
            f"- **Energy reconciliation:** Daily, weekly, and monthly active energy all aggregate from the same "
            f"60-day synthetic base ({total_energy} kcal total).\n"
            f"- **Workout reconciliation:** Workout type summary, weekly totals, and monthly totals all aggregate "
            f"from the same deterministic in-memory workout schedule ({total_workouts} workouts, {total_duration} min total). "
            "Individual workout session rows are not emitted as a separate CSV, so per-week or per-month breakdowns by "
            "workout type cannot be derived from these four summary CSVs alone.\n"
        ),
        encoding="utf-8",
    )

    render_charts(daily_records, workout_rows, figures_dir)

    (reports_dir / "portfolio_public_report.md").write_text(
        (
            "# Public Portfolio Report (Synthetic Demo)\n\n"
            "This report and its charts are generated only from deterministic synthetic sample data covering "
            "2024-01-01 through 2024-02-29 (60 valid calendar days). It demonstrates the pipeline structure, "
            "reconciled summary reporting, and privacy controls; it makes no clinical conclusions.\n\n"
            f"- Synthetic total active energy (daily = weekly = monthly): {total_energy} kcal\n"
            f"- Synthetic total workouts (workout summary = weekly = monthly): {total_workouts} sessions ({total_duration} min)\n"
            "- Weekly boundary convention: Monday-Sunday (`Synthetic Week 9` is a 4-day partial week, `is_partial_period=True`).\n"
            "- Note: Session-level workout records are not published separately, so per-period breakdowns by workout type are not derivable from the summary CSVs alone.\n"
        ),
        encoding="utf-8",
    )

    (excel_dir / "README.md").write_text(
        (
            "Public Excel demo is not regenerated by `scripts/generate_public_demo.py`. "
            "Rebuilding `synthetic_health_analytics_summary.xlsx` requires the separate Node.js builder "
            "(`scripts/generate_public_excel_demo.mjs` with `@oai/artifact-tool`) or an updated pure-Python builder.\n"
        ),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    generate_public_demo(args.output_root.resolve())
    print("public demo generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
