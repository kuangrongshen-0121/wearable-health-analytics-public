# Synthetic Sample Data

Deterministic fictional data generated for public demos over 60 consecutive valid calendar days (2024-01-01 through 2024-02-29, leap year). It is not derived from any Apple Health record and contains no identity, route, real body-composition, device, or diagnosis data.

## Period Definitions & Cross-Table Reconciliation

- **Weekly boundaries:** Monday-Sunday calendar weeks (`week_start` to `week_end`). `Synthetic Week 9` (2024-02-26 to 2024-02-29) covers 4 days and is marked `is_partial_period=True`.
- **Monthly boundaries:** Full calendar months (`2024-01`: 31 days; `2024-02`: 29 days).
- **Energy reconciliation:** Daily, weekly, and monthly active energy all aggregate from the same 60-day synthetic base (41422 kcal total).
- **Workout reconciliation:** Workout type summary, weekly totals, and monthly totals all aggregate from the same deterministic in-memory workout schedule (52 workouts, 3100 min total). Individual workout session rows are not emitted as a separate CSV, so per-week or per-month breakdowns by workout type cannot be derived from these four summary CSVs alone.
