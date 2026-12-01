"""Isolated tests for the public synthetic demo generator."""

from __future__ import annotations

import calendar
import csv
import os
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_public_demo import generate_public_demo

PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("windows_drive_path", re.compile(r"(?:^|[^A-Za-z0-9_])[A-Za-z]:\\")),
    ("windows_user_path", re.compile(r"(?i)(?:^|[^A-Za-z0-9_])users\\[^\\\s]+")),
    ("posix_home_path", re.compile(r"(?i)(?:^|[^A-Za-z0-9_])/(?:users|home)/[^/\s]+")),
    ("cloud_sync_path", re.compile(r"(?i)\bonedrive\b")),
    ("private_source_reference", re.compile(r"(?i)(?:export\.xml|\bbody_mass\b|\bgpx\b)")),
]


def find_privacy_violations(text: str) -> list[str]:
    """Return privacy check categories matched in text without exposing matched values."""
    return [category for category, pattern in PRIVACY_PATTERNS if pattern.search(text)]


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class PublicDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        base_env = os.environ.get("PUBLIC_DEMO_TEST_ROOT")
        if base_env:
            base_dir = Path(base_env)
            base_dir.mkdir(parents=True, exist_ok=True)
            cls.test_root = Path(tempfile.mkdtemp(prefix="run_", dir=base_dir))
        else:
            cls.test_root = Path(tempfile.mkdtemp(prefix="wearable_public_demo_test_"))

        cls.run_a = cls.test_root / "run_a"
        cls.run_b = cls.test_root / "run_b"
        generate_public_demo(cls.run_a)
        generate_public_demo(cls.run_b)

        cls.daily = read_csv_rows(cls.run_a / "data" / "sample" / "synthetic_daily_summary.csv")
        cls.weekly = read_csv_rows(cls.run_a / "data" / "sample" / "synthetic_weekly_summary.csv")
        cls.monthly = read_csv_rows(cls.run_a / "data" / "sample" / "synthetic_monthly_summary.csv")
        cls.workouts = read_csv_rows(cls.run_a / "data" / "sample" / "synthetic_workout_summary.csv")

    def assert_no_privacy_violations(self, label: str, content: str) -> None:
        violations = find_privacy_violations(content)
        if violations:
            self.fail(f"Privacy check failed for {label}: {', '.join(violations)}")

    def test_valid_consecutive_dates(self) -> None:
        dates = [date.fromisoformat(row["date"]) for row in self.daily]
        self.assertEqual(len(dates), 60)
        self.assertEqual(len(set(dates)), 60)
        self.assertEqual(dates[0], date(2024, 1, 1))
        self.assertEqual(dates[-1], date(2024, 2, 29))
        for prev, curr in zip(dates, dates[1:]):
            self.assertEqual((curr - prev).days, 1)
        self.assertNotIn("2024-02-30", [row["date"] for row in self.daily])

    def test_energy_reconciliation_across_daily_weekly_monthly(self) -> None:
        daily_by_date = {date.fromisoformat(r["date"]): int(r["active_energy_kcal"]) for r in self.daily}
        daily_total = sum(daily_by_date.values())
        weekly_total = sum(int(r["weekly_active_energy"]) for r in self.weekly)
        monthly_total = sum(int(r["monthly_active_energy"]) for r in self.monthly)

        self.assertEqual(daily_total, weekly_total)
        self.assertEqual(daily_total, monthly_total)

        for week in self.weekly:
            w_start = date.fromisoformat(week["week_start"])
            w_end = date.fromisoformat(week["week_end"])
            expected_energy = sum(e for d, e in daily_by_date.items() if w_start <= d <= w_end)
            self.assertEqual(int(week["weekly_active_energy"]), expected_energy)

        for month in self.monthly:
            m_start = date.fromisoformat(month["month_start"])
            m_end = date.fromisoformat(month["month_end"])
            expected_energy = sum(e for d, e in daily_by_date.items() if m_start <= d <= m_end)
            self.assertEqual(int(month["monthly_active_energy"]), expected_energy)

    def test_workout_totals_reconcile_across_tables(self) -> None:
        type_count = sum(int(r["workout_count"]) for r in self.workouts)
        weekly_count = sum(int(r["weekly_workout_count"]) for r in self.weekly)
        monthly_count = sum(int(r["monthly_workout_count"]) for r in self.monthly)
        self.assertEqual(type_count, weekly_count)
        self.assertEqual(type_count, monthly_count)

        type_dur = sum(int(r["total_duration_min"]) for r in self.workouts)
        weekly_dur = sum(int(r["weekly_workout_duration_min"]) for r in self.weekly)
        monthly_dur = sum(int(r["monthly_workout_duration_min"]) for r in self.monthly)
        self.assertEqual(type_dur, weekly_dur)
        self.assertEqual(type_dur, monthly_dur)

    def test_weekly_and_monthly_boundaries_and_partial_periods(self) -> None:
        total_week_days = 0
        for idx, week in enumerate(self.weekly, start=1):
            w_start = date.fromisoformat(week["week_start"])
            w_end = date.fromisoformat(week["week_end"])
            days_in_period = int(week["days_in_period"])
            self.assertEqual(w_start.weekday(), 0)
            self.assertEqual(days_in_period, (w_end - w_start).days + 1)
            self.assertEqual(week["is_partial_period"], str(days_in_period < 7))
            if idx < len(self.weekly):
                self.assertEqual(days_in_period, 7)
                self.assertEqual(week["is_partial_period"], "False")
                self.assertEqual(w_end.weekday(), 6)
            else:
                self.assertEqual(days_in_period, 4)
                self.assertEqual(week["is_partial_period"], "True")
                self.assertEqual(w_end, date(2024, 2, 29))
            total_week_days += days_in_period
        self.assertEqual(total_week_days, len(self.daily))

        total_month_days = 0
        for month in self.monthly:
            m_start = date.fromisoformat(month["month_start"])
            m_end = date.fromisoformat(month["month_end"])
            days_in_period = int(month["days_in_period"])
            expected_days = calendar.monthrange(m_start.year, m_start.month)[1]
            self.assertEqual(days_in_period, (m_end - m_start).days + 1)
            self.assertEqual(days_in_period, expected_days)
            self.assertEqual(month["is_partial_period"], "False")
            total_month_days += days_in_period
        self.assertEqual(total_month_days, len(self.daily))

    def test_deterministic_repeatability(self) -> None:
        rel_files = [
            "data/sample/synthetic_daily_summary.csv",
            "data/sample/synthetic_weekly_summary.csv",
            "data/sample/synthetic_monthly_summary.csv",
            "data/sample/synthetic_workout_summary.csv",
            "data/sample/README.md",
            "outputs_public/figures/synthetic_daily_active_energy.png",
            "outputs_public/figures/synthetic_workout_distribution.png",
            "outputs_public/reports/portfolio_public_report.md",
            "outputs_public/excel/README.md",
        ]
        for rel in rel_files:
            bytes_a = (self.run_a / rel).read_bytes()
            bytes_b = (self.run_b / rel).read_bytes()
            self.assertGreater(len(bytes_a), 0, rel)
            self.assertEqual(bytes_a, bytes_b, f"Mismatch between repeated runs for {rel}")
            if rel.endswith(".png"):
                self.assertTrue(bytes_a.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_privacy_safe_outputs(self) -> None:
        text_files = [
            "data/sample/synthetic_daily_summary.csv",
            "data/sample/synthetic_weekly_summary.csv",
            "data/sample/synthetic_monthly_summary.csv",
            "data/sample/synthetic_workout_summary.csv",
            "data/sample/README.md",
            "outputs_public/reports/portfolio_public_report.md",
            "outputs_public/excel/README.md",
        ]
        for rel in text_files:
            content = (self.run_a / rel).read_text(encoding="utf-8")
            self.assert_no_privacy_violations(rel, content)

    def test_privacy_scanner_ordinary_words_and_fictional_paths(self) -> None:
        ordinary_text = "Synthetic demo report for user walking home workout data in 2024."
        self.assertEqual(find_privacy_violations(ordinary_text), [])

        fictional_win = r"Saved to C:\Users\example_user\Documents\report.csv"
        self.assertEqual(
            find_privacy_violations(fictional_win),
            ["windows_drive_path", "windows_user_path"],
        )

        fictional_mac = "/Users/example_user/project/file.csv"
        fictional_linux = "/home/demo/file.csv"
        self.assertEqual(find_privacy_violations(fictional_mac), ["posix_home_path"])
        self.assertEqual(find_privacy_violations(fictional_linux), ["posix_home_path"])

        with self.assertRaises(AssertionError) as ctx:
            self.assert_no_privacy_violations("fictional_sample.md", fictional_win)
        err_msg = str(ctx.exception)
        self.assertIn("fictional_sample.md", err_msg)
        self.assertIn("windows_drive_path", err_msg)
        self.assertNotIn("example_user", err_msg)
        self.assertNotIn("C:\\", err_msg)


if __name__ == "__main__":
    unittest.main()
