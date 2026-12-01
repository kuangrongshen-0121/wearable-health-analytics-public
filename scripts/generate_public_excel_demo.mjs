import fs from "node:fs/promises";
import path from "node:path";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const root = path.resolve(process.argv[2]);
const sample = path.join(root, "data", "sample");
const out = path.join(root, "outputs_public", "excel", "synthetic_health_analytics_summary.xlsx");

const TEXT_HEADERS = new Set(["week", "month", "workout_type"]);
const INTEGER_HEADERS = new Set([
  "active_energy_kcal",
  "heart_rate_bpm",
  "step_count",
  "days_in_period",
  "weekly_active_energy",
  "weekly_workout_count",
  "weekly_workout_duration_min",
  "monthly_active_energy",
  "monthly_workout_count",
  "monthly_workout_duration_min",
  "workout_count",
  "total_duration_min",
]);
const DECIMAL_HEADERS = new Set(["walking_running_distance_km"]);

function parse(text) {
  return text.trim().split(/\r?\n/).map((line) => line.split(","));
}

async function csv(name) {
  return parse(await fs.readFile(path.join(sample, name), "utf8"));
}

function isDateHeader(header) {
  return header === "date" || header.endsWith("_start") || header.endsWith("_end");
}

function toTypedRows(rows) {
  const headers = (rows[0] || []).map((h) => String(h || "").trim().toLowerCase());
  return rows.map((row, rowIndex) =>
    row.map((rawValue, colIndex) => {
      if (rowIndex === 0 || rawValue === "") return rawValue;
      const header = headers[colIndex] || "";
      const text = String(rawValue).trim();
      if (TEXT_HEADERS.has(header)) return text;
      if (isDateHeader(header) && /^\d{4}-\d{2}-\d{2}$/.test(text)) {
        return new Date(`${text}T00:00:00Z`);
      }
      if (header.startsWith("is_")) {
        if (text === "True") return true;
        if (text === "False") return false;
      }
      if (INTEGER_HEADERS.has(header) || DECIMAL_HEADERS.has(header)) {
        const num = Number(text);
        if (Number.isFinite(num)) return num;
      }
      return rawValue;
    }),
  );
}

function columnLetter(index) {
  return String.fromCharCode(64 + index);
}

function addSheet(workbook, name, rows, title, typed = false) {
  const worksheet = workbook.worksheets.add(name);
  worksheet.showGridLines = false;
  worksheet.getRange("A1").values = [[title]];
  const cols = columnLetter(rows[0].length);
  const endRow = rows.length + 2;
  worksheet.getRange(`A1:${cols}1`).merge();
  worksheet.getRange("A1").format = {
    fill: "#0F172A",
    font: { bold: true, color: "#FFFFFF", size: 14 },
  };
  worksheet.getRange(`A3:${cols}${endRow}`).values = typed ? toTypedRows(rows) : rows;
  worksheet.getRange(`A3:${cols}3`).format = {
    fill: "#2563EB",
    font: { bold: true, color: "#FFFFFF" },
    wrapText: true,
  };
  worksheet.getRange(`A3:${cols}${endRow}`).format.autofitColumns();
  worksheet.getRange(`A3:${cols}${endRow}`).format.autofitRows();

  if (typed && rows.length > 1) {
    const headers = rows[0].map((h) => String(h || "").trim().toLowerCase());
    for (let col = 0; col < headers.length; col += 1) {
      const header = headers[col];
      const dataRange = worksheet.getRangeByIndexes(3, col, rows.length - 1, 1);
      if (isDateHeader(header)) {
        dataRange.format.numberFormat = "yyyy-mm-dd";
        worksheet.getRangeByIndexes(0, col, endRow, 1).format.columnWidth = 16;
      } else if (DECIMAL_HEADERS.has(header)) {
        dataRange.format.numberFormat = "0.0";
      } else if (INTEGER_HEADERS.has(header)) {
        dataRange.format.numberFormat = "#,##0";
      } else if (TEXT_HEADERS.has(header)) {
        dataRange.format.numberFormat = "@";
      }
    }
  }

  worksheet.freezePanes.freezeRows(3);
}

const workbook = Workbook.create();
addSheet(
  workbook,
  "README",
  [
    ["Item", "Details"],
    ["Workbook type", "Synthetic demo workbook"],
    ["Synthetic window", "2024-01-01 to 2024-02-29 (60 consecutive valid calendar days, leap year)"],
    ["Data source", "data/sample/ deterministic fictional CSV files"],
    ["Reconciliation", "Daily, weekly (Monday-Sunday), monthly, and workout totals reconcile across sheets"],
    ["Privacy", "No real Apple Health records, identity, routes, body composition, device IDs, or diagnoses"],
  ],
  "Synthetic Health Analytics Demo",
);
addSheet(workbook, "Synthetic Daily Summary", await csv("synthetic_daily_summary.csv"), "Synthetic Daily Summary", true);
addSheet(workbook, "Synthetic Weekly Summary", await csv("synthetic_weekly_summary.csv"), "Synthetic Weekly Summary", true);
addSheet(workbook, "Synthetic Monthly Summary", await csv("synthetic_monthly_summary.csv"), "Synthetic Monthly Summary", true);
addSheet(workbook, "Synthetic Workout Summary", await csv("synthetic_workout_summary.csv"), "Synthetic Workout Summary", true);
addSheet(
  workbook,
  "Data Dictionary",
  [
    ["Field", "Meaning"],
    ["date", "Synthetic calendar date (YYYY-MM-DD, 2024-01-01 to 2024-02-29)"],
    ["active_energy_kcal", "Synthetic daily active energy (kcal)"],
    ["heart_rate_bpm", "Synthetic example heart-rate summary (bpm)"],
    ["week_start / week_end", "Monday-Sunday calendar week boundaries"],
    ["month_start / month_end", "Calendar month boundaries"],
    ["days_in_period / is_partial_period", "Days included in period and partial-period indicator"],
    ["workout_count / total_duration_min", "Synthetic recorded workout count and total duration (minutes)"],
  ],
  "Data Dictionary",
);
addSheet(
  workbook,
  "Privacy Notes",
  [
    ["Rule", "Requirement"],
    ["Source", "Synthetic data only"],
    ["Exclusions", "No real identity, route, real weight, device ID, or diagnosis"],
    ["Use", "Demonstrates reporting workflow only; non-clinical"],
  ],
  "Privacy Notes",
);
addSheet(
  workbook,
  "Limitations",
  [
    ["Limitation"],
    ["Values are fictional and cannot support real-world or clinical conclusions"],
    ["Synthetic Week 9 (2024-02-26 to 2024-02-29) is a 4-day trailing partial week"],
    ["Session-level workout records are not published separately, so per-period breakdowns by workout type are not derivable"],
  ],
  "Limitations",
);

await fs.mkdir(path.dirname(out), { recursive: true });
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(out);
console.log(out);
