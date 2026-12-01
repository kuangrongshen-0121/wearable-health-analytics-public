"""Read-only regression verifier for the public synthetic Excel workbook."""

from __future__ import annotations

import argparse
import calendar
import csv
import datetime
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

EXPECTED_SHEETS = [
    "README",
    "Synthetic Daily Summary",
    "Synthetic Weekly Summary",
    "Synthetic Monthly Summary",
    "Synthetic Workout Summary",
    "Data Dictionary",
    "Privacy Notes",
    "Limitations",
]

ERROR_TOKEN_RE = re.compile(r"(#REF!|#DIV/0!|#VALUE!|#NAME\?|#N/A|#NUM!|#NULL!|#CALC!|#SPILL!)")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INT_RE = re.compile(r"^-?\d+$")

PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("windows_drive_path", re.compile(r"(?:^|[^A-Za-z0-9_])[A-Za-z]:\\")),
    ("windows_user_path", re.compile(r"(?i)(?:^|[^A-Za-z0-9_])users\\[^\\\s]+")),
    ("posix_home_path", re.compile(r"(?i)(?:^|[^A-Za-z0-9_])/(?:users|home)/[^/\s]+")),
    ("cloud_sync_path", re.compile(r"(?i)\bonedrive\b")),
    ("private_source_reference", re.compile(r"(?i)(?:export\.xml|\bbody_mass\b|\bgpx\b)")),
]


@dataclass(frozen=True)
class TableSpec:
    sheet_name: str
    csv_name: str
    headers: tuple[str, ...]
    date_cols: frozenset[str] = frozenset()
    int_cols: frozenset[str] = frozenset()
    float_cols: frozenset[str] = frozenset()
    text_cols: frozenset[str] = frozenset()
    bool_cols: frozenset[str] = frozenset()


TABLE_SPECS: tuple[TableSpec, ...] = (
    TableSpec(
        sheet_name="Synthetic Daily Summary",
        csv_name="synthetic_daily_summary.csv",
        headers=(
            "date",
            "active_energy_kcal",
            "heart_rate_bpm",
            "step_count",
            "walking_running_distance_km",
        ),
        date_cols=frozenset({"date"}),
        int_cols=frozenset({"active_energy_kcal", "heart_rate_bpm", "step_count"}),
        float_cols=frozenset({"walking_running_distance_km"}),
    ),
    TableSpec(
        sheet_name="Synthetic Weekly Summary",
        csv_name="synthetic_weekly_summary.csv",
        headers=(
            "week",
            "week_start",
            "week_end",
            "days_in_period",
            "is_partial_period",
            "weekly_active_energy",
            "weekly_workout_count",
            "weekly_workout_duration_min",
        ),
        date_cols=frozenset({"week_start", "week_end"}),
        int_cols=frozenset(
            {
                "days_in_period",
                "weekly_active_energy",
                "weekly_workout_count",
                "weekly_workout_duration_min",
            }
        ),
        text_cols=frozenset({"week"}),
        bool_cols=frozenset({"is_partial_period"}),
    ),
    TableSpec(
        sheet_name="Synthetic Monthly Summary",
        csv_name="synthetic_monthly_summary.csv",
        headers=(
            "month",
            "month_start",
            "month_end",
            "days_in_period",
            "is_partial_period",
            "monthly_active_energy",
            "monthly_workout_count",
            "monthly_workout_duration_min",
        ),
        date_cols=frozenset({"month_start", "month_end"}),
        int_cols=frozenset(
            {
                "days_in_period",
                "monthly_active_energy",
                "monthly_workout_count",
                "monthly_workout_duration_min",
            }
        ),
        text_cols=frozenset({"month"}),
        bool_cols=frozenset({"is_partial_period"}),
    ),
    TableSpec(
        sheet_name="Synthetic Workout Summary",
        csv_name="synthetic_workout_summary.csv",
        headers=("workout_type", "workout_count", "total_duration_min"),
        int_cols=frozenset({"workout_count", "total_duration_min"}),
        text_cols=frozenset({"workout_type"}),
    ),
)

SPEC_BY_SHEET: dict[str, TableSpec] = {spec.sheet_name: spec for spec in TABLE_SPECS}


class VerificationError(Exception):
    """Raised when a structural, type, reconciliation, or privacy check fails."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only verification of public synthetic CSVs and Excel workbook."
    )
    parser.add_argument(
        "--candidate-root",
        type=Path,
        required=True,
        help="Explicit synthetic candidate root containing data/sample/ and outputs_public/excel/.",
    )
    return parser.parse_args(argv)


def parse_csv_rows(raw_rows: list[list[str]], spec: TableSpec) -> list[dict[str, object]]:
    """Validate fixed CSV headers, row widths, and strict field types without echoing raw values."""
    if not raw_rows:
        raise VerificationError(f"{spec.csv_name}: empty_csv_file")

    if tuple(raw_rows[0]) != spec.headers:
        raise VerificationError(f"{spec.csv_name} row 1: unexpected_csv_headers")

    if len(raw_rows) < 2:
        raise VerificationError(f"{spec.csv_name}: empty_csv_data")

    parsed_rows: list[dict[str, object]] = []
    expected_width = len(spec.headers)
    for row_idx, raw_row in enumerate(raw_rows[1:], start=2):
        if len(raw_row) != expected_width:
            raise VerificationError(f"{spec.csv_name} row {row_idx}: unexpected_csv_row_width")

        parsed: dict[str, object] = {}
        for col_idx, (col_name, raw_val) in enumerate(zip(spec.headers, raw_row), start=1):
            loc = f"{spec.csv_name} row {row_idx} col {col_idx}"
            if col_name in spec.date_cols:
                if not ISO_DATE_RE.match(raw_val):
                    raise VerificationError(f"{loc}: invalid_csv_date")
                try:
                    parsed[col_name] = datetime.date.fromisoformat(raw_val)
                except ValueError as exc:
                    raise VerificationError(f"{loc}: invalid_csv_date") from exc
            elif col_name in spec.int_cols:
                if not INT_RE.match(raw_val):
                    raise VerificationError(f"{loc}: invalid_csv_integer")
                parsed[col_name] = int(raw_val)
            elif col_name in spec.float_cols:
                try:
                    num_val = float(raw_val)
                except ValueError as exc:
                    raise VerificationError(f"{loc}: invalid_csv_float") from exc
                if not math.isfinite(num_val):
                    raise VerificationError(f"{loc}: invalid_csv_float")
                parsed[col_name] = num_val
            elif col_name in spec.bool_cols:
                if raw_val == "True":
                    parsed[col_name] = True
                elif raw_val == "False":
                    parsed[col_name] = False
                else:
                    raise VerificationError(f"{loc}: invalid_csv_boolean")
            elif col_name in spec.text_cols:
                if raw_val == "":
                    raise VerificationError(f"{loc}: empty_csv_text")
                parsed[col_name] = raw_val
            else:
                raise VerificationError(f"{loc}: unknown_schema_column")
        parsed_rows.append(parsed)
    return parsed_rows


def load_csv_table(csv_path: Path, spec: TableSpec) -> list[dict[str, object]]:
    if not csv_path.is_file():
        raise VerificationError(f"{spec.csv_name}: missing_csv_file")
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            raw_rows = list(csv.reader(handle))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise VerificationError(f"{spec.csv_name}: unreadable_or_invalid_csv") from exc
    return parse_csv_rows(raw_rows, spec)


def scan_workbook_cells(workbook: openpyxl.Workbook) -> None:
    """Scan all sheets for native Excel error cells, error tokens, and privacy patterns."""
    for sheet_name in workbook.sheetnames:
        worksheet = workbook[sheet_name]
        for row_idx, row in enumerate(worksheet.iter_rows(values_only=False), start=1):
            for col_idx, cell in enumerate(row, start=1):
                loc = f"{sheet_name} row {row_idx} col {col_idx}"
                if cell.data_type == "e":
                    raise VerificationError(f"{loc}: excel_error_cell")
                val = cell.value
                if isinstance(val, str):
                    if ERROR_TOKEN_RE.search(val):
                        raise VerificationError(f"{loc}: excel_error_token")
                    for category, pattern in PRIVACY_PATTERNS:
                        if pattern.search(val):
                            raise VerificationError(f"{loc}: {category}")


def verify_sheet_against_csv(
    workbook: openpyxl.Workbook,
    spec: TableSpec,
    parsed_rows: list[dict[str, object]],
) -> None:
    worksheet = workbook[spec.sheet_name]
    expected_width = len(spec.headers)

    actual_headers = [worksheet.cell(3, col_idx).value for col_idx in range(1, expected_width + 1)]
    if tuple(actual_headers) != spec.headers:
        raise VerificationError(f"{spec.sheet_name} row 3: unexpected_excel_headers")

    for col_idx in range(expected_width + 1, worksheet.max_column + 1):
        for row_idx in range(3, worksheet.max_row + 1):
            if worksheet.cell(row_idx, col_idx).value is not None:
                raise VerificationError(f"{spec.sheet_name} row {row_idx} col {col_idx}: unexpected_extra_column")

    actual_data_rows = worksheet.max_row - 3
    if actual_data_rows != len(parsed_rows):
        raise VerificationError(f"{spec.sheet_name}: row_count_mismatch")

    for row_idx, expected_row in enumerate(parsed_rows, start=4):
        for col_idx, col_name in enumerate(spec.headers, start=1):
            cell = worksheet.cell(row_idx, col_idx)
            loc = f"{spec.sheet_name} row {row_idx} col {col_idx}"
            if cell.data_type == "e":
                raise VerificationError(f"{loc}: excel_error_cell")

            val = cell.value
            expected_val = expected_row[col_name]

            if col_name in spec.date_cols:
                if not cell.is_date or not isinstance(val, (datetime.datetime, datetime.date)):
                    raise VerificationError(f"{loc}: expected_excel_date")
                if isinstance(val, datetime.datetime):
                    if val.tzinfo is not None:
                        raise VerificationError(f"{loc}: unexpected_timezone_component")
                    if val.time() != datetime.time(0, 0):
                        raise VerificationError(f"{loc}: unexpected_time_component")
                    actual_date = val.date()
                else:
                    actual_date = val
                if actual_date != expected_val:
                    raise VerificationError(f"{loc}: date_value_mismatch")
            elif col_name in spec.int_cols:
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    raise VerificationError(f"{loc}: expected_exact_integer")
                if isinstance(val, float) and (not math.isfinite(val) or not val.is_integer()):
                    raise VerificationError(f"{loc}: expected_exact_integer")
                if int(val) != expected_val:
                    raise VerificationError(f"{loc}: int_value_mismatch")
            elif col_name in spec.float_cols:
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    raise VerificationError(f"{loc}: expected_numeric_float")
                num_val = float(val)
                if not math.isfinite(num_val):
                    raise VerificationError(f"{loc}: expected_numeric_float")
                if abs(num_val - float(expected_val)) >= 1e-6:
                    raise VerificationError(f"{loc}: float_value_mismatch")
            elif col_name in spec.text_cols:
                if not isinstance(val, str):
                    raise VerificationError(f"{loc}: expected_text_cell")
                if val != expected_val:
                    raise VerificationError(f"{loc}: text_value_mismatch")
            elif col_name in spec.bool_cols:
                if not isinstance(val, bool) or cell.data_type != "b":
                    raise VerificationError(f"{loc}: expected_boolean_cell")
                if val is not expected_val:
                    raise VerificationError(f"{loc}: boolean_value_mismatch")


def verify_synthetic_rules(tables: dict[str, list[dict[str, object]]]) -> tuple[int, int, int]:
    daily = tables["Synthetic Daily Summary"]
    weekly = tables["Synthetic Weekly Summary"]
    monthly = tables["Synthetic Monthly Summary"]
    workouts = tables["Synthetic Workout Summary"]

    dates: list[datetime.date] = [row["date"] for row in daily]  # type: ignore[misc]
    if len(dates) != 60 or len(set(dates)) != 60:
        raise VerificationError("Synthetic Daily Summary: expected_60_unique_dates")
    if dates[0] != datetime.date(2024, 1, 1) or dates[-1] != datetime.date(2024, 2, 29):
        raise VerificationError("Synthetic Daily Summary: unexpected_date_window")
    for idx, (prev_d, curr_d) in enumerate(zip(dates, dates[1:]), start=5):
        if (curr_d - prev_d).days != 1:
            raise VerificationError(f"Synthetic Daily Summary row {idx} col 1: non_consecutive_date")

    daily_by_date: dict[datetime.date, int] = {
        row["date"]: int(row["active_energy_kcal"])  # type: ignore[index,arg-type]
        for row in daily
    }
    daily_energy = sum(daily_by_date.values())

    if len(weekly) != 9:
        raise VerificationError("Synthetic Weekly Summary: expected_9_weeks")
    total_week_days = 0
    for idx, week in enumerate(weekly, start=1):
        w_start: datetime.date = week["week_start"]  # type: ignore[assignment]
        w_end: datetime.date = week["week_end"]  # type: ignore[assignment]
        days_in_period = int(week["days_in_period"])  # type: ignore[arg-type]
        is_partial = bool(week["is_partial_period"])
        if w_start.weekday() != 0 or days_in_period != (w_end - w_start).days + 1:
            raise VerificationError(f"Synthetic Weekly Summary row {idx + 3}: invalid_week_boundary")
        expected_partial = idx == len(weekly)
        expected_days = 4 if expected_partial else 7
        if days_in_period != expected_days or is_partial is not expected_partial:
            raise VerificationError(f"Synthetic Weekly Summary row {idx + 3}: invalid_partial_period_flag")
        expected_energy = sum(e for d, e in daily_by_date.items() if w_start <= d <= w_end)
        if int(week["weekly_active_energy"]) != expected_energy:  # type: ignore[arg-type]
            raise VerificationError(f"Synthetic Weekly Summary row {idx + 3}: energy_reconciliation_mismatch")
        total_week_days += days_in_period
    if total_week_days != len(daily):
        raise VerificationError("Synthetic Weekly Summary: total_days_mismatch")

    if len(monthly) != 2:
        raise VerificationError("Synthetic Monthly Summary: expected_2_months")
    total_month_days = 0
    for idx, month in enumerate(monthly, start=1):
        m_start: datetime.date = month["month_start"]  # type: ignore[assignment]
        m_end: datetime.date = month["month_end"]  # type: ignore[assignment]
        days_in_period = int(month["days_in_period"])  # type: ignore[arg-type]
        is_partial = bool(month["is_partial_period"])
        expected_days = calendar.monthrange(m_start.year, m_start.month)[1]
        if days_in_period != expected_days or days_in_period != (m_end - m_start).days + 1:
            raise VerificationError(f"Synthetic Monthly Summary row {idx + 3}: invalid_month_boundary")
        if is_partial is not False:
            raise VerificationError(f"Synthetic Monthly Summary row {idx + 3}: unexpected_partial_month")
        expected_energy = sum(e for d, e in daily_by_date.items() if m_start <= d <= m_end)
        if int(month["monthly_active_energy"]) != expected_energy:  # type: ignore[arg-type]
            raise VerificationError(f"Synthetic Monthly Summary row {idx + 3}: energy_reconciliation_mismatch")
        total_month_days += days_in_period
    if total_month_days != len(daily):
        raise VerificationError("Synthetic Monthly Summary: total_days_mismatch")

    weekly_energy = sum(int(r["weekly_active_energy"]) for r in weekly)  # type: ignore[arg-type]
    monthly_energy = sum(int(r["monthly_active_energy"]) for r in monthly)  # type: ignore[arg-type]
    if not (daily_energy == weekly_energy == monthly_energy == 41422):
        raise VerificationError("Cross-table energy: total_energy_mismatch")

    workout_count = sum(int(r["workout_count"]) for r in workouts)  # type: ignore[arg-type]
    weekly_workouts = sum(int(r["weekly_workout_count"]) for r in weekly)  # type: ignore[arg-type]
    monthly_workouts = sum(int(r["monthly_workout_count"]) for r in monthly)  # type: ignore[arg-type]
    if not (workout_count == weekly_workouts == monthly_workouts == 52):
        raise VerificationError("Cross-table workouts: total_count_mismatch")

    workout_dur = sum(int(r["total_duration_min"]) for r in workouts)  # type: ignore[arg-type]
    weekly_dur = sum(int(r["weekly_workout_duration_min"]) for r in weekly)  # type: ignore[arg-type]
    monthly_dur = sum(int(r["monthly_workout_duration_min"]) for r in monthly)  # type: ignore[arg-type]
    if not (workout_dur == weekly_dur == monthly_dur == 3100):
        raise VerificationError("Cross-table workouts: total_duration_mismatch")

    return daily_energy, workout_count, workout_dur


def verify_workbook_and_tables(
    workbook: openpyxl.Workbook,
    tables: dict[str, list[dict[str, object]]],
) -> tuple[int, int, int]:
    if workbook.sheetnames != EXPECTED_SHEETS:
        raise VerificationError("Workbook: unexpected_sheet_list")
    scan_workbook_cells(workbook)
    for spec in TABLE_SPECS:
        verify_sheet_against_csv(workbook, spec, tables[spec.sheet_name])
    return verify_synthetic_rules(tables)


def verify_candidate(candidate_root: Path) -> tuple[int, int, int]:
    sample_dir = candidate_root / "data" / "sample"
    xlsx_path = candidate_root / "outputs_public" / "excel" / "synthetic_health_analytics_summary.xlsx"
    if not xlsx_path.is_file():
        raise VerificationError("synthetic_health_analytics_summary.xlsx: missing_workbook")

    tables = {spec.sheet_name: load_csv_table(sample_dir / spec.csv_name, spec) for spec in TABLE_SPECS}

    try:
        workbook = openpyxl.load_workbook(xlsx_path, data_only=False)
    except (
        OSError,
        zipfile.BadZipFile,
        InvalidFileException,
        ET.ParseError,
        KeyError,
        ValueError,
        TypeError,
    ) as exc:
        raise VerificationError("synthetic_health_analytics_summary.xlsx: invalid_or_unreadable_workbook") from exc

    try:
        return verify_workbook_and_tables(workbook, tables)
    finally:
        workbook.close()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        energy_kcal, workout_count, workout_min = verify_candidate(args.candidate_root.resolve())
    except VerificationError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(
        f"PASS: 4 data sheets verified (60 days, 9 weeks, 2 months, "
        f"{energy_kcal:,} kcal, {workout_count} workouts, {workout_min:,} min; "
        "0 Excel error cells; checked cell text matched 0 configured path/source patterns)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
