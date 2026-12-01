"""Isolated tests for scripts/clean_synthetic_demo.py."""

from __future__ import annotations

import csv
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.clean_synthetic_demo import clean_activity_log

PRIVACY_PATTERNS = [
    re.compile(r"(?:^|[^A-Za-z0-9_])[A-Za-z]:\\"),
    re.compile(r"(?i)(?:^|[^A-Za-z0-9_])users\\[^\\\s]+"),
    re.compile(r"(?i)(?:^|[^A-Za-z0-9_])/(?:users|home)/[^/\s]+"),
    re.compile(r"(?i)\bonedrive\b"),
    re.compile(r"(?i)(?:export\.xml|\bbody_mass\b|\bgpx\b)"),
]


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class CleanSyntheticDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        base_env = os.environ.get("CLEANING_DEMO_TEST_ROOT")
        if base_env:
            base_dir = Path(base_env)
            base_dir.mkdir(parents=True, exist_ok=True)
            cls.out_root = Path(tempfile.mkdtemp(prefix="clean_run_", dir=base_dir))
        else:
            cls.out_root = Path(tempfile.mkdtemp(prefix="wearable_clean_demo_test_"))

        cls.run_a = cls.out_root / "run_a"
        cls.run_b = cls.out_root / "run_b"
        cls.raw_csv = PROJECT_ROOT / "data" / "cleaning_demo" / "synthetic_raw_activity_log.csv"
        cls.stats_a = clean_activity_log(cls.raw_csv, cls.run_a)
        cls.stats_b = clean_activity_log(cls.raw_csv, cls.run_b)

        cls.cleaned_rows = read_csv_rows(cls.run_a / "cleaned_activity_log.csv")
        cls.daily_rows = read_csv_rows(cls.run_a / "cleaned_daily_summary.csv")

    def test_row_counts_and_filter_stats(self) -> None:
        self.assertEqual(self.stats_a["raw_rows"], 16)
        self.assertEqual(self.stats_a["exact_duplicates_dropped"], 2)
        self.assertEqual(self.stats_a["invalid_timestamps_dropped"], 2)
        self.assertEqual(self.stats_a["cleaned_rows"], 12)
        self.assertEqual(self.stats_a["outlier_counts"], {"active_energy_kcal": 2, "heart_rate_bpm": 3, "step_count": 1})
        self.assertEqual(self.stats_a["missing_counts"], {"active_energy_kcal": 1, "heart_rate_bpm": 3, "step_count": 0})
        self.assertEqual(len(self.cleaned_rows), 12)

    def test_utc_normalization_and_invalid_timestamp_removal(self) -> None:
        by_id = {row["record_id"]: row for row in self.cleaned_rows}
        self.assertNotIn("R009", by_id)
        self.assertNotIn("R010", by_id)
        self.assertEqual(by_id["R002"]["timestamp_utc"], "2024-03-01T13:00:00Z")
        self.assertEqual(by_id["R005"]["timestamp_utc"], "2024-03-02T02:30:00Z")
        self.assertEqual(by_id["R005"]["utc_date"], "2024-03-02")

    def test_outliers_nulled_and_missing_never_zero_filled(self) -> None:
        by_id = {row["record_id"]: row for row in self.cleaned_rows}
        self.assertEqual(by_id["R004"]["heart_rate_bpm"], "")
        self.assertEqual(by_id["R004"]["active_energy_kcal"], "190")
        self.assertEqual(by_id["R006"]["heart_rate_bpm"], "")
        self.assertEqual(by_id["R007"]["active_energy_kcal"], "")
        self.assertEqual(by_id["R008"]["active_energy_kcal"], "")
        self.assertEqual(by_id["R011"]["active_energy_kcal"], "")
        self.assertEqual(by_id["R012"]["heart_rate_bpm"], "")
        self.assertEqual(by_id["R012"]["step_count"], "")
        self.assertEqual(by_id["R013"]["heart_rate_bpm"], "")

        by_date = {row["date"]: row for row in self.daily_rows}
        self.assertEqual(by_date["2024-03-01"]["total_active_energy_kcal"], "725")
        self.assertEqual(by_date["2024-03-01"]["mean_heart_rate_bpm"], "76.0")
        self.assertEqual(by_date["2024-03-02"]["total_active_energy_kcal"], "380")
        self.assertEqual(by_date["2024-03-02"]["mean_heart_rate_bpm"], "81.5")
        self.assertEqual(by_date["2024-03-03"]["total_active_energy_kcal"], "600")
        self.assertEqual(by_date["2024-03-03"]["mean_heart_rate_bpm"], "")
        self.assertEqual(by_date["2024-03-03"]["total_step_count"], "5800")

    def test_deterministic_and_matches_committed_outputs(self) -> None:
        committed_dir = PROJECT_ROOT / "outputs_public" / "cleaning_demo"
        for filename in ("cleaned_activity_log.csv", "cleaned_daily_summary.csv", "cleaning_quality_summary.md"):
            bytes_a = (self.run_a / filename).read_bytes()
            bytes_b = (self.run_b / filename).read_bytes()
            bytes_committed = (committed_dir / filename).read_bytes()
            self.assertEqual(bytes_a, bytes_b)
            self.assertEqual(bytes_a, bytes_committed)
            if filename.endswith(".md") or filename.endswith(".csv"):
                text = bytes_a.decode("utf-8")
                for pattern in PRIVACY_PATTERNS:
                    self.assertIsNone(pattern.search(text))


if __name__ == "__main__":
    unittest.main()
