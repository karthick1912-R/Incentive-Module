# Incentive Management System

A full-stack Python (Flask) + SQLite application that calculates, validates
and reports flat-rate delivery-crew incentives for Drivers and up to six
Carpenters per trip, driven by Delivery Tracker (DT) and Work Tracker (WT)
documents. Every rule below was transcribed directly from the source policy
(`docs/`) - none were assumed or invented; where the source was genuinely
silent or self-contradictory, the resolution taken is called out explicitly.

## Quick start

```bash
pip install -r requirements.txt
python scripts/init_db.py      # creates tables, rate/eligibility masters, default users
python scripts/seed_demo.py    # loads a curated demo dataset (scenarios A-R, see below)
python run.py                  # http://localhost:5000
```

Default logins (change after first login):

| Username      | Password    | Role       |
|---------------|-------------|------------|
| admin         | admin123    | Admin      |
| supervisor1   | super123    | Supervisor |
| manager1      | manager123  | Manager    |

Run the calculation engine from **Run Calculation** in the sidebar (or
`POST /calculation/run`) after uploading/seeding data - it is idempotent and
safe to re-run.

Run the test suite:

```bash
pytest tests/ -q
```

## Project structure

```
app/
  models/           SQLAlchemy models (one file per domain area)
  services/         all business logic - no business logic lives in routes/templates
    eligibility_engine.py    DT/WT eligibility grid + hard/conditional complaints
    crm_engine.py            CRM "During Delivery" cross-check
    conflict_engine.py       one-incentive-per-day / DT-vs-WT / multi-WT resolution
    incentive_calculator.py  orchestrates the full pipeline -> IncentiveResult rows
    exception_service.py     Supervisor -> Manager exception workflow
    excel_import.py          DT / WT / CRM upload parsers
    rate_matching.py         delivery-type normalization against Rate Master
    sla.py, settings_service.py, rules_data.py
  routes/           Flask blueprints (thin - call into services)
  templates/        server-rendered Jinja2 views
scripts/
  init_db.py        creates tables + seeds Rate Master / Eligibility Grid / users
  seed_demo.py       loads the A-R demo dataset described below
tests/              pytest suite - one file per engine, plus full-pipeline scenario tests
docs/               source policy documents (as text extracts) this system was built from
```

## The calculation pipeline

```
Employee Master eligibility (Incentive Yes/No)
  -> DT/WT header status gate (must be CLOSED)
  -> per-line Eligibility Grid lookup (Invoice Status, Delivery Status, Complaint Reason)
  -> hard-ineligible complaint short-circuit (kills the whole DT, no exception)
  -> conditional complaint next-working-day SLA check (resolved -> eligible, else -> exception)
  -> CRM "During Delivery" cross-check (mismatch -> exception)
  -> Supervisor -> Manager exception review overrides
  -> DT-vs-WT / multi-WT conflict resolution (one incentive per employee per day)
  -> IncentiveResult rows (per employee, per DT/WT, per day)
```

Re-running the calculation is a safe upsert (`emp_id + work_date + source_type
+ source_no` is a unique key) - existing rows are updated in place rather
than duplicated, which is also what the "one incentive per employee per day"
test in `tests/test_incentive_calculator.py::test_recalculation_is_idempotent`
checks for.

## Business rules implemented (traced to source)

1. **One incentive per employee per day, no exceptions.** Enforced by
   `conflict_engine.resolve_conflicts` grouping every candidate by
   `(emp_id, work_date)` and guaranteeing at most one `ELIGIBLE` row per group.
2. **DT always outranks WT.** When both exist for the same employee/day, the
   higher amount wins; on an exact tie, DT wins (locked answer, Section C1).
   The **suppressed record is always labeled "DT Exists"**, even when the WT
   was the actual winner and the DT lost (locked answer, Section C2 - a
   fixed label regardless of direction).
3. **Multiple WTs on the same day collapse to one.** Only the
   highest-amount WT is paid; every other WT for that employee/day is marked
   Ineligible with reason "Higher WT Applied".
4. **UPC vs Local priority.** The source resolves this via straight amount
   comparison (higher wins), and every WT category's UPC rate is defined
   higher than its own Local rate, so UPC naturally wins whenever it's the
   higher-value document - implemented as amount comparison, not a separate
   category rule, per the explicit locked example: *"WT-XYZ-Local-10 vs
   WT-ABC-Upcountry-15 -> eligible for ABC at 15, XYZ not paid."*
5. **No duplicate incentive calculation.** The unique constraint on
   `IncentiveResult` plus upsert-on-recalculate guarantees this structurally,
   not just by convention.
6. **Full validation pipeline before any payout**, in this exact order:
   Employee Master flag -> DT/WT Closed status -> Eligibility Grid -> hard
   complaint -> conditional complaint SLA -> CRM cross-check -> exception
   review -> conflict resolution.

### Employee Master override

`Incentive = No` on the Employee Master **immediately and globally**
excludes that employee from every incentive engine, report and queue -
`Status = Not Eligible`, `Reason = "Employee designated as non-incentive
eligible."` This overrides every other rule (source: Section 3).

### DT eligibility

- DT must be `CLOSED` (header-level gate only - line statuses inside a
  Closed DT are evaluated independently, per locked answer B4).
- The Eligibility Grid (`app/services/rules_data.py::ELIGIBILITY_GRID_ROWS`)
  is a byte-for-byte transcription of the "Rules" sheet's Invoice
  Status/Delivery Status/Complaint Reason grid.
- `RETURN` and `PARTIAL_RETURN` delivery statuses are always Eligible
  (delivery effort was expended). `PARTIAL_RETURN` does not appear in the
  written policy but is grouped with `RETURN` on the same reasoning, since
  the real data confirms it's a partial-delivery variant, not a failure to
  attempt delivery.
- `OPEN` invoice status + `DELIVERED` delivery status is Eligible (confirmed
  in the requirements Q&A, answer B3) - being Eligible does not require the
  invoice itself to be financially Closed.
- **Hard ineligible, no exception, ever:** `Handling Damage-WH` and
  `Refixing (Team)` on any line kill the *entire* DT for *every* crew
  member. No Supervisor review is possible for these two reasons.
- **Conditional complaints** (every other complaint reason in the grid, and
  the Postponed reason `SC-Crew Specific issues`): the engine searches
  forward for the same Invoice Number appearing resolved (no longer
  Complaint) on a new DT or any WT, within `sla_working_days` **working**
  days (Sundays and configured Holidays skipped; both configurable by
  Admin under System Settings). Resolved in time -> DT stays Eligible.
  Not resolved -> an Exception Case is raised for the Supervisor queue.
- `POSTPONED` delivery status with **no** reason recorded defaults to
  Eligible, matching the grid's overwhelming majority default (13 of 14
  Postponed reasons are `Exception=No, Eligible`).

### WT eligibility

The source policy defines no line-level complaint grid for WT (that grid is
explicitly titled "Invoice Status (**DT**)"). By symmetry with "DT Status
should be in Closed status", a WT is only processed once its **WT Status is
CLOSED** - this is a documented extension, not found verbatim in the source.

### Delivery-type / rate matching

Rate Master rows are matched by a normalized (lower-cased, punctuation-
stripped) comparison against the canonical name **and** a list of aliases,
because live trip data spells delivery types differently from the rate
table (e.g. rate table `"Project Del.-IE"` vs. WT data `"Project delivery"` -
flagged as contradiction C1 in the requirements Q&A and resolved as "same
type, different label"). `OTHERS` has no rate row at all and is always
non-incentivized (locked answer A3).

`PHOTOSHOOT/MARKETING` is seeded at **25/30 AED**, not the workbook's
original 10/15 - this was an explicit correction in the requirements Q&A
(Section A), carried through consistently.

### CRM cross-check

- Only `Complaint Type = "During Delivery"` rows are cross-checked. `PDC`
  rows are stored (for the Complaints report) and are permanently excluded
  from the eligibility engine.
- Match key is **Invoice Number AND SKU together** (not Invoice Number
  alone) - only that specific line is affected.
- The "1st Delivery Attempt" for an Invoice+SKU pair is the DT line with the
  earliest DT Date.
- If that DT line already shows `Delivery Status = COMPLAINT` for the same
  SKU, the existing DT eligibility rules already cover it - no new action.
- Otherwise (CRM says complaint, DT does not), a `CRM_MISMATCH` Exception
  Case is raised for the Supervisor queue.
- A Manager's final Ineligible verdict on a CRM exception **zeroes the
  incentive entirely** for that employee on that date (no fallback to a
  same-day WT) - locked answer D4.

### Supervisor / Manager exception workflow

Every exception (unresolved conditional complaint, or CRM mismatch) is held
- **both** the DT and any same-day WT for that employee are held, unpaid,
until resolved (`conflict_engine`'s "Pending Exception Hold"). The
Supervisor gives a preliminary verdict with **mandatory remarks**, which
then escalates to the Manager for final Approve/Reject (single or bulk).
Only the Manager's decision is final and updates the payable incentive.

### Reports

- **Staff-Wise Eligibility Report** - per employee: DT/WT trip counts,
  eligible/ineligible trip counts, and Projected Incentive Amount (only
  `Eligible`-status trips are summed).
- **DT/WT Performance Report** - per trip record: team, status, incentive
  amount, payment status. `On-Time %` and `Quality Score` render as `N/A`:
  no source data field (DT_LINES, WT, or CRM) tracks either metric, so they
  are left honestly blank rather than fabricated.
- **Day-Wise Trip View** - `YYYY-MM-DD · N Trips · M Staff · Payable Total
  Z AED`, grouped by work date.
- **Exception Review Queue** - searchable by Employee ID, DT No, and
  Delivery Date in any combination.

## Demo dataset (`scripts/seed_demo.py`)

One small, hand-checkable scenario per rule (dates in June 2026), each
asserted against in `tests/test_incentive_calculator.py`:

| Scenario | What it proves |
|---|---|
| A | `Handling Damage-WH` kills the entire DT, no exception |
| B | `Refixing (Team)` kills the entire DT, no exception |
| C | Conditional complaint resolved next working day -> stays Eligible |
| D | Conditional complaint unresolved -> Supervisor Eligible -> Manager approves -> paid |
| E | Conditional complaint unresolved -> Supervisor Ineligible -> Manager approves -> 0 AED |
| F | `RETURN` status -> Eligible |
| G | `OPEN` + `DELIVERED` -> Eligible |
| H | `PARTIAL_RETURN` -> Eligible |
| I | Employee Master `Incentive=No` excludes only that employee |
| J | DT vs WT same-day tie -> DT wins |
| K | WT higher than DT -> WT wins, DT still labeled "DT Exists" |
| L | Two WTs same day -> only the higher one pays, other labeled "Higher WT Applied" |
| M | WT `OTHERS` delivery type -> non-incentivized |
| N | DT not Closed -> ignored entirely (no result row at all) |
| O | CRM "During Delivery" mismatch -> Exception raised |
| P | CRM `PDC` row -> stored, excluded, no exception |
| Q | CRM confirms a complaint the DT already flagged -> no new exception |
| R | SLA correctly skips a configured holiday **and** the following Sunday |

## Uploading real data

The Upload Center (`/uploads/`) accepts `.xlsx`/`.xlsm` files for DT, WT and
CRM data. Each importer scans every sheet in the workbook and uses the first
one whose header row contains the required columns for that type (so a
multi-sheet policy workbook can be uploaded directly to any of the three
endpoints without pre-splitting it):

- **DT**: `DT No, DT Date, Invoice No, Invoice Status (DT), Delivery Status, ...`
- **WT**: `WT Number, WT Status, Delivery Type, WT Type, Delivery Date, ...`
- **CRM**: `Invoice Number, Complaint Type, Created Date, ...`

Every row is validated independently - a bad row is logged to that upload's
error log (visible from the Upload Center) without aborting the rest of the
file. Employees referenced by crew columns that don't yet exist in the
Employee Master are auto-created (name from the sheet, `Incentive=Yes`) so
imports never fail on a missing FK; an Admin can review/correct them
afterward in Employee Master.
