"""Positive and negative regression tests for scripts/verify_public_excel_demo.py."""

from __future__ import annotations

import copy
import datetime
import io
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import openpyxl

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_public_demo import (
    END_DATE,
    START_DATE,
    aggregate_monthly,
    aggregate_weekly,
    aggregate_workouts_by_type,
    build_synthetic_daily_records,
    build_synthetic_workout_sessions,
)
from scripts.verify_public_excel_demo import (
    EXPECTED_SHEETS,
    SPEC_BY_SHEET,
    VerificationError,
    main as verifier_main,
    parse_csv_rows,
    verify_candidate,
    verify_workbook_and_tables,
)


def build_valid_in_memory_fixture() -> tuple[openpyxl.Workbook, dict[str, list[dict[str, object]]], dict[str, list[list[str]]]]:
    """Create a valid synthetic workbook and matching CSV tables entirely in memory."""
    daily_records = build_synthetic_daily_records(START_DATE, END_DATE)
    workout_sessions = build_synthetic_workout_sessions(START_DATE, END_DATE)

    raw_csvs: dict[str, list[list[str]]] = {
        "Synthetic Daily Summary": [
            ["date", "active_energy_kcal", "heart_rate_bpm", "step_count", "walking_running_distance_km"],
            *[
                [
                    str(r["date"]),
                    str(r["active_energy_kcal"]),
                    str(r["heart_rate_bpm"]),
                    str(r["step_count"]),
                    str(r["walking_running_distance_km"]),
                ]
                for r in daily_records
            ],
        ],
        "Synthetic Weekly Summary": [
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
            *[[str(v) for v in row] for row in aggregate_weekly(daily_records, workout_sessions)],
        ],
        "Synthetic Monthly Summary": [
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
            *[[str(v) for v in row] for row in aggregate_monthly(daily_records, workout_sessions)],
        ],
        "Synthetic Workout Summary": [
            ["workout_type", "workout_count", "total_duration_min"],
            *[[str(v) for v in row] for row in aggregate_workouts_by_type(workout_sessions)],
        ],
    }

    tables = {sheet: parse_csv_rows(rows, SPEC_BY_SHEET[sheet]) for sheet, rows in raw_csvs.items()}

    workbook = openpyxl.Workbook()
    default_sheet = workbook.active
    workbook.remove(default_sheet)

    for sheet_name in EXPECTED_SHEETS:
        ws = workbook.create_sheet(sheet_name)
        if sheet_name not in SPEC_BY_SHEET:
            ws.cell(1, 1, sheet_name)
            ws.cell(3, 1, "Item")
            ws.cell(3, 2, "Details")
            ws.cell(4, 1, "Synthetic")
            ws.cell(4, 2, "Fictional demo metadata")
            continue

        spec = SPEC_BY_SHEET[sheet_name]
        ws.cell(1, 1, sheet_name)
        for col_idx, header in enumerate(spec.headers, start=1):
            ws.cell(3, col_idx, header)
        for row_idx, row_dict in enumerate(tables[sheet_name], start=4):
            for col_idx, col_name in enumerate(spec.headers, start=1):
                val = row_dict[col_name]
                if col_name in spec.date_cols:
                    cell = ws.cell(row_idx, col_idx, datetime.datetime.combine(val, datetime.time(0, 0)))  # type: ignore[arg-type]
                    cell.number_format = "yyyy-mm-dd"
                else:
                    ws.cell(row_idx, col_idx, val)

    return workbook, tables, raw_csvs


class VerifyPublicExcelDemoTests(unittest.TestCase):
    def test_valid_in_memory_workbook_passes(self) -> None:
        workbook, tables, _ = build_valid_in_memory_fixture()
        try:
            self.assertEqual(verify_workbook_and_tables(workbook, tables), (41422, 52, 3100))
        finally:
            workbook.close()

    def test_rejects_extra_column_in_excel_and_csv(self) -> None:
        workbook, tables, raw_csvs = build_valid_in_memory_fixture()
        try:
            ws = workbook["Synthetic Daily Summary"]
            ws.cell(3, 6, "extra_col")
            ws.cell(4, 6, 999)
            with self.assertRaises(VerificationError) as ctx:
                verify_workbook_and_tables(workbook, tables)
            self.assertIn("unexpected_extra_column", str(ctx.exception))
        finally:
            workbook.close()

        extra_csv = copy.deepcopy(raw_csvs["Synthetic Workout Summary"])
        extra_csv[0].append("extra_col")
        extra_csv[1].append("1")
        with self.assertRaises(VerificationError) as ctx:
            parse_csv_rows(extra_csv, SPEC_BY_SHEET["Synthetic Workout Summary"])
        self.assertIn("unexpected_csv_headers", str(ctx.exception))

        wide_row_csv = copy.deepcopy(raw_csvs["Synthetic Workout Summary"])
        wide_row_csv[1].append("1")
        with self.assertRaises(VerificationError) as ctx:
            parse_csv_rows(wide_row_csv, SPEC_BY_SHEET["Synthetic Workout Summary"])
        self.assertIn("unexpected_csv_row_width", str(ctx.exception))

    def test_rejects_fractional_number_in_integer_column(self) -> None:
        workbook, tables, _ = build_valid_in_memory_fixture()
        try:
            ws = workbook["Synthetic Workout Summary"]
            ws.cell(4, 2, 23.25)
            with self.assertRaises(VerificationError) as ctx:
                verify_workbook_and_tables(workbook, tables)
            self.assertIn("expected_exact_integer", str(ctx.exception))
        finally:
            workbook.close()

    def test_rejects_invalid_boolean_in_csv_and_excel(self) -> None:
        workbook, tables, raw_csvs = build_valid_in_memory_fixture()
        try:
            bad_bool_csv = copy.deepcopy(raw_csvs["Synthetic Weekly Summary"])
            bad_bool_csv[1][4] = "INVALID_BOOL"
            with self.assertRaises(VerificationError) as ctx:
                parse_csv_rows(bad_bool_csv, SPEC_BY_SHEET["Synthetic Weekly Summary"])
            self.assertIn("invalid_csv_boolean", str(ctx.exception))

            ws = workbook["Synthetic Weekly Summary"]
            ws.cell(4, 5, "False")
            with self.assertRaises(VerificationError) as ctx2:
                verify_workbook_and_tables(workbook, tables)
            self.assertIn("expected_boolean_cell", str(ctx2.exception))
        finally:
            workbook.close()

    def test_rejects_date_with_nonzero_time_component(self) -> None:
        workbook, tables, _ = build_valid_in_memory_fixture()
        try:
            ws = workbook["Synthetic Daily Summary"]
            cell = ws.cell(4, 1, datetime.datetime(2024, 1, 1, 13, 30, 0))
            cell.number_format = "yyyy-mm-dd"
            with self.assertRaises(VerificationError) as ctx:
                verify_workbook_and_tables(workbook, tables)
            self.assertIn("unexpected_time_component", str(ctx.exception))
        finally:
            workbook.close()

    def test_rejects_bad_number_with_sentinel_without_echoing_via_cli(self) -> None:
        sentinel = "SENTINEL_BAD_NUM_98765"
        _, _, raw_csvs = build_valid_in_memory_fixture()
        bad_csv = copy.deepcopy(raw_csvs["Synthetic Workout Summary"])
        bad_csv[1][1] = sentinel
        with self.assertRaises(VerificationError) as ctx:
            parse_csv_rows(bad_csv, SPEC_BY_SHEET["Synthetic Workout Summary"])
        self.assertIn("invalid_csv_integer", str(ctx.exception))
        self.assertNotIn(sentinel, str(ctx.exception))

        base_env = os.environ.get("PUBLIC_DEMO_EXCEL_TEST_ROOT")
        if base_env:
            base_dir = Path(base_env)
            base_dir.mkdir(parents=True, exist_ok=True)
            cand_dir = Path(tempfile.mkdtemp(prefix="neg_cli_", dir=base_dir))
        else:
            cand_dir = Path(tempfile.mkdtemp(prefix="wearable_excel_neg_cli_"))

        sample_dir = cand_dir / "data" / "sample"
        excel_dir = cand_dir / "outputs_public" / "excel"
        sample_dir.mkdir(parents=True, exist_ok=True)
        excel_dir.mkdir(parents=True, exist_ok=True)

        file_map = {
            "Synthetic Daily Summary": "synthetic_daily_summary.csv",
            "Synthetic Weekly Summary": "synthetic_weekly_summary.csv",
            "Synthetic Monthly Summary": "synthetic_monthly_summary.csv",
            "Synthetic Workout Summary": "synthetic_workout_summary.csv",
        }
        for sheet_name, filename in file_map.items():
            rows = bad_csv if sheet_name == "Synthetic Workout Summary" else raw_csvs[sheet_name]
            (sample_dir / filename).write_text("\n".join(",".join(r) for r in rows) + "\n", encoding="utf-8")

        (excel_dir / "synthetic_health_analytics_summary.xlsx").write_text("not_an_xlsx_archive", encoding="utf-8")

        stderr_buf = io.StringIO()
        with redirect_stderr(stderr_buf):
            rc = verifier_main(["--candidate-root", str(cand_dir)])
        err_text = stderr_buf.getvalue()
        self.assertNotEqual(rc, 0)
        self.assertIn("invalid_csv_integer", err_text)
        self.assertNotIn(sentinel, err_text)
        self.assertNotIn("Traceback", err_text)
        self.assertIsNone(re.search(r"[A-Za-z]:\\", err_text))

        # Now make the CSV valid and verify corrupt workbook failure also stays sanitized
        (sample_dir / "synthetic_workout_summary.csv").write_text(
            "\n".join(",".join(r) for r in raw_csvs["Synthetic Workout Summary"]) + "\n",
            encoding="utf-8",
        )
        stderr_buf_wb = io.StringIO()
        with redirect_stderr(stderr_buf_wb):
            rc_wb = verifier_main(["--candidate-root", str(cand_dir)])
        err_wb = stderr_buf_wb.getvalue()
        self.assertNotEqual(rc_wb, 0)
        self.assertIn("invalid_or_unreadable_workbook", err_wb)
        self.assertNotIn("Traceback", err_wb)
        self.assertIsNone(re.search(r"[A-Za-z]:\\", err_wb))

    def test_rejects_native_excel_error_cells(self) -> None:
        workbook, tables, _ = build_valid_in_memory_fixture()
        try:
            ws = workbook["Limitations"]
            err_cell = ws.cell(4, 1, "#NUM!")
            self.assertEqual(err_cell.data_type, "e")
            with self.assertRaises(VerificationError) as ctx:
                verify_workbook_and_tables(workbook, tables)
            self.assertIn("excel_error_cell", str(ctx.exception))
        finally:
            workbook.close()

    def test_existing_repo_public_candidate_passes_read_only(self) -> None:
        self.assertEqual(verify_candidate(PROJECT_ROOT), (41422, 52, 3100))


if __name__ == "__main__":
    unittest.main()
