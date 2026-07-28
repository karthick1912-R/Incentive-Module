Clarification Questions
I want to build an incentive working application for my delivery, warehouse and Joinery operations
Rocket
That sounds like a great app to build! Since this is a build request, you'll want to head over to the Build path to get started.
Here's how:
Start a new thread from the Rocket home screen
Select Build as your mode
Describe your app — mention the three operations (delivery, warehouse, and joinery), what kind of incentives you want to track (performance targets, bonuses, KPIs, etc.), and who the users are (managers, workers, or both)
If it would help, I can first put together a product strategy or feature spec for your incentive app — covering what features typically work well for multi-operation workforce incentive systems — and you can @ that research into your Build thread to give the builder a strong head start.
Would you like that research first, or are you ready to jump straight into Build?
Incentive_Policy_application-1784625340886.xlsx
XLSX
Read through the file where I have mentioned logics and ask me questions wherever you want clarifcation of logic
Rocket
I'll go through your incentive policy file, map out the logic across all the sheets, and surface the questions where I need clarification from you.
Rocket
I've completed a thorough analysis of all four sheets in your workbook. Below is a full extraction of the incentive logic I found, followed by structured clarifying questions grouped by operation area. These are the ambiguities, gaps, and contradictions that need resolution before the app can be built.

Summary of Extracted Logic
Your workbook defines an incentive system for delivery crews (Driver + up to 6 Carpenters) across two document types:
[TABLE]
Document | Delivery Types | Rates (Local / UPC)
DT (Delivery Task) | Customer Place | 25 / 30
WT (Work Ticket) | Project Del.-IE | 25 / 30
WT | Item Dropping/Extra Manpower | 10 / 15
WT | STN | 10 / 15
WT | COMPLAINT-PDC | 10 / 15
WT | PHOTOSHOOT/MARKETING | 10 / 15
[/TABLE]
Core rules: DT must be Closed → eligibility evaluated per invoice line → one incentive per employee per date → if DT and WT conflict, take the higher amount → CRM cross-check for complaints within 0–3 days of delivery.

Clarifying Questions
A. Incentive Rate & Unit of Measurement
What unit are the rates (10, 15, 25, 30)? AED per trip? Per invoice line? Per DT/WT header? The policy says "per DT based on the given condition" — does that mean one flat amount per DT regardless of how many invoice lines are on it?
Is the rate per crew member or per team? If a DT has 1 Driver + 3 Carpenters, does each person get 25 AED (Local), or is 25 split among them?
"OTHERS" delivery type appears in the WT data (e.g., WT000004) but is not listed in the rate table. What rate applies to "OTHERS"? Is it unmapped intentionally (no incentive), or is it a data-entry variant that maps to one of the defined types?

B. Eligibility Logic — Complaint/Exception Flow
Supervisor Discretion — what's the workflow? For exception cases (where eligibility = "Eligible / Ineligible"), how does the supervisor mark their decision in the system? Is it a binary Approve/Reject, or do they provide a reason? What's the SLA/deadline?
Granularity of eligibility: line-level vs. invoice-level vs. DT-level? If a DT has 5 invoice lines and 1 line has a complaint (e.g., "Handling Damage-WH" = Ineligible), does the entire DT become ineligible, or is the incentive still paid with that one line excluded? If partially eligible, how is the incentive amount affected (since the rate seems flat, not per-line)?
"RETURN" delivery status appears in the data but is absent from the eligibility grid. How should RETURN lines be treated — Eligible, Ineligible, or Exception requiring supervisor review?
"OPEN" invoice status with "DELIVERED" delivery status — this combination appears in the actual DT_LINES data (Row 2: Invoice Status = OPEN, Delivery Status = DELIVERED), but the eligibility grid only shows OPEN paired with "Complaint." Is OPEN + DELIVERED eligible, ineligible, or pending?
What happens when the DT is Closed but some invoice lines are still OPEN? The rule says "DT Status should be in Closed status," but does every line within that DT also need to be CLOSED/DELIVERED for incentive processing, or is it enough that the DT header is Closed?

C. DT vs. WT Conflict Resolution
The "higher incentive" comparison — at what level? If an employee has a DT with rate 25 (Local) and a WT with rate 25 (Local, Project Delivery) on the same date, they're equal. Which takes precedence in a tie?
The ineligibility reason is always "DT exists" — even when DT loses? The policy says mark the lower one as Ineligible with reason "DT exists." But what if the WT amount is higher and DT is the one suppressed? Should the reason be "WT exists" in that case, or is "DT exists" a fixed label regardless of direction?
Does the comparison happen before or after supervisor discretion is resolved? If a DT line is in Exception status awaiting supervisor approval, and a WT also exists on the same date — do we wait for resolution, or immediately pick the WT?

D. CRM Cross-Check Logic
What defines "1st Delivery Attempt"? Is it the earliest DT Date for that Sales Order + SKU combination, or is there an explicit attempt-number field?
Matching key between CRM and DT: The policy says "match the Sales Order (SO) with the DT Level Report." CRM has Sales Order No. (col AB) and DT_LINES has Invoice No (col AF). Are these the same field, or is there a separate SO number on DT_LINES that I'm not seeing? How exactly do you join these two datasets?
"Complains-Fresh Del (0–3 days)" — is the 0–3 day window based on Lead Days (col BE in CRM)? The formula is Registration Date − Delivery Date. Should the app filter CRM records where Lead Days ≤ 3, or is there another logic?
What happens after the supervisor marks a CRM-flagged exception as "Ineligible"? Is the incentive simply zeroed out, or does it trigger a clawback if the incentive was already provisionally calculated?

E. Warehouse & Joinery Operations
The workbook mentions "warehouse" and "joinery" operations in scope, but I see no explicit joinery incentive rules. Are joinery workers the Carpenters (Carp1–Carp6) already on DT/WT crews, or is there a separate incentive structure for in-workshop joinery/assembly work?
Warehouse-specific incentives: The WT types include "Item Dropping/Extra Manpower" and "STN" — are these the warehouse incentives? Or is there an additional warehouse productivity incentive (e.g., picks per hour, loading accuracy) that hasn't been documented yet?
Who are the eligible warehouse roles? The current structure only references Driver + Carpenter 1–6. Are there warehouse-specific roles (pickers, loaders, forklift operators) who earn incentives under different rules?

F. Calculation Timing & Data Pipeline
When is the incentive calculated — daily, weekly, or monthly? The CRM check happens at "month-end," but the DT/WT eligibility could theoretically be evaluated in real-time. What's the intended processing cadence?
Are incentives provisional until the CRM check completes? If DT eligibility is determined on Day 1 but the CRM cross-check happens at month-end, does the crew see a "provisional" incentive that could be revoked, or is everything held until month-end for final payout?
Historical data scope: The DT_LINES sheet has ~7,200 rows. Is this one month of data? Should the app process incentives for only the current month, or maintain a rolling history?

G. Edge Cases & Missing Definitions
Empty Carpenter slots: Many DTs have only 1–2 carpenters (Carp3–Carp6 are blank). Confirmed: only filled slots receive incentive? No minimum crew size requirement?
Multiple invoices per DT: A single DT (e.g., DT000838) has many invoice lines. If some lines are Eligible and some are Ineligible/Exception — what's the rule for the overall DT incentive? Is it all-or-nothing, or proportional?
"Shipped Qty = 0" with "RETURN" status: These lines clearly weren't delivered. Are they silently excluded from incentive calc, or do they actively make the DT ineligible?
WT with no line-level complaint/status tracking: The WT sheet has Line Status but no Delivery Status, Complaint Reason, or Invoice Status columns matching the DT structure. Does the eligibility grid apply to WT at all, or does WT eligibility work differently (e.g., WT is eligible if WT Status = Closed, period)?
The unique key is "DT No + Invoice No" — what's the unique key for WT? Is it "WT Number + Line Invoice Number"?

H. App Workflow & Permissions
Who are the user roles? At minimum I see: System (automated calc), Delivery Supervisor (approves exceptions), and presumably Finance/HR (final payout). Are there others? Can crew members view their own incentive status?
Supervisor discretion — is there a time limit? If the supervisor doesn't act on an exception within X days, does it auto-approve, auto-reject, or escalate?
Audit trail requirements: Does the app need to log who approved/rejected each exception, with timestamps and reasons?
Dispute/appeal process: If a crew member disagrees with an "Ineligible" ruling, is there a formal appeal workflow the app should support?

Contradictions & Assumptions Needing Confirmation
[TABLE]
# | Issue | What I Assumed | Needs Confirmation
C1 | Rate table says "Project Del.-IE" but WT data says "Project delivery" | These are the same type (display name vs. system name) | Yes/No?
C2 | Eligibility grid is labeled "Invoice Status (DT)" | Same grid applies to WT lines as well | Yes/No?
C3 | "DT exists" reason applied to lower incentive | Only DTs suppress WTs, not the reverse | Clarify
C4 | DT_LINES has no "Local/UPC" column | The Type column (col F, values: "Local") maps to the rate table's Local/UPC distinction | Confirm
C5 | CRM "Complaint Description" maps to DT "Complaint Reason" | These fields use identical values for matching | Confirm
[/TABLE]

Suggested Next Steps
Resolve the 30 questions above — I can reformat them as a shareable checklist for stakeholders.
Define the joinery incentive rules if they exist separately from the Carpenter roles on DT/WT.
Map the full data pipeline (source systems → app → payout) once timing and roles are confirmed — I can produce a process flow diagram.
Would you like me to prioritize any section, convert this into a document for stakeholder review, or start drafting the logic specification once you have answers?
As of now we will only build delivery crew incentives
Rocket
Noted — warehouse and joinery incentives are out of scope for this build. That removes Section E entirely (Questions 16–18) and clears up several ambiguities around roles and warehouse-specific WT types.
Here's what that scope decision keeps in play and what it removes:

✅ Still In Scope
[TABLE]
Area | Covers
DT incentives | Driver + Carp1–6 on Customer Place / Fresh Delivery tasks
WT incentives | Same crew on Project Del.-IE, Item Dropping/Extra Manpower, COMPLAINT-PDC, PHOTOSHOOT/MARKETING
DT vs. WT conflict rule | Higher-of-two logic on same date
CRM cross-check | Fresh complaint (0–3 days) validation at month-end
Supervisor exception workflow | Complaint/postponed eligibility decisions
[/TABLE]

❌ Removed From Scope
[TABLE]
Removed | Reason
Questions 16–18 (Warehouse & Joinery) | Out of scope per your decision
WT types STN and PHOTOSHOOT/MARKETING | These serve warehouse/marketing ops, not delivery crew — confirm you want these excluded too?
Warehouse-role eligibility (pickers, loaders, etc.) | Not delivery crew
[/TABLE]

🔔 One Flag Before We Continue
STN and PHOTOSHOOT/MARKETING both appear in the WT rate table at 10/15 AED. Since you're scoping to delivery crew only:
STN (Stock Transfer Notes) — typically a warehouse-to-warehouse movement. Should this be excluded?
PHOTOSHOOT/MARKETING — outbound trips by the delivery team for marketing activity. The crew is delivery crew, but the task isn't a delivery. Include or exclude?
Once you confirm those two, the remaining open questions drop to 24 focused delivery-crew questions across 7 areas. Want me to export those as a clean stakeholder document (PDF or HTML) for your team to work through?
We will consider these metrics
Rocket
Got it — STN and PHOTOSHOOT/MARKETING are included in the delivery crew incentive build.
Here's the fully confirmed scope:

✅ Final Delivery Crew Incentive Scope
[TABLE]
Document | Delivery Type | Used For | Local Rate | UPC Rate
DT | Customer Place | Fresh Delivery | 25 | 30
WT | Project Del.-IE | Project Delivery | 25 | 30
WT | Item Dropping/Extra Manpower | Customer Delivery Support | 10 | 15
WT | STN | Stock Transfer | 10 | 15
WT | COMPLAINT-PDC | Complaint - PDC | 10 | 15
WT | PHOTOSHOOT/MARKETING | Marketing Activity Out of WH | 10 | 15
[/TABLE]
Eligible crew per trip: Driver + Carpenter 1–6 (all filled slots) Rule: One incentive per employee per delivery date — highest of DT or WT wins

The scope is now clean and complete. The 24 remaining clarifying questions across 7 areas (Rates, Eligibility, Conflict Resolution, CRM Cross-check, Calculation Timing, Edge Cases, App Workflow) are all directly relevant to this build.
Would you like me to:
A) Export these as a clean PDF/HTML document for stakeholder sign-off
B) Work through the questions with you right now one section at a time
C) Move straight to drafting the full logic specification, flagging assumptions where answers are still pending
Lets walk through the questions right now, then we will decide on the output formats
Rocket
Perfect — let's go section by section. I'll present each group, you answer, and I'll log everything as we go. We'll build the full spec from your answers at the end.

Section A — Incentive Rate & Unit of Measurement
3 questions

A1. What unit are the rates (10, 15, 25, 30)?
The policy says incentive is calculated per DT/WT — but it's unclear what the number represents. Which is it?
🔵 AED per trip (flat amount per DT or WT header, regardless of lines)
🔵 AED per invoice line (multiplied by the number of lines on the trip)
🔵 AED per item/qty (multiplied by total quantities delivered)
🔵 Something else (e.g., percentage of invoice value)

A2. Is the rate per crew member or shared across the team?
If a DT has 1 Driver + 3 Carpenters and the rate is 25 AED (Local):
🔵 Each person gets 25 AED → total payout = 100 AED for that trip
🔵 25 AED is split equally among the crew → each gets ~6.25 AED
🔵 Driver and Carpenters get different rates → separate rate tiers exist

A3. "OTHERS" delivery type appears in the live WT data (e.g., WT000004) but has no rate in the table.
🔵 No incentive — "OTHERS" is intentionally excluded
🔵 Maps to an existing type — it's a data-entry variant (if so, which one?)
🔵 Needs its own rate — tell me what it should be

Take your time — answer all three and we'll move straight to Section B (Eligibility Logic).
WT PHOTOSHOOT/MARKETING Marketing Activity Out of WH 25 30
Rocket
Logged — rate correction confirmed:
[TABLE]
Document | Delivery Type | Used For | Local | UPC
WT | PHOTOSHOOT/MARKETING | Marketing Activity Out of WH |  → 25 |  → 30
[/TABLE]
The workbook had this at 10/15 — the correct rates are 25 Local / 30 UPC, same tier as Fresh Delivery and Project Delivery. I'll carry this through the spec.

Still need your answers on the three open questions before we move to Section B:
A1. What do the numbers represent — AED per trip, per invoice line, per qty, or something else?
A2. Does each crew member earn the rate individually, or is it split across the team? (e.g., Driver + 3 Carpenters on a 25 AED Local DT — does the total payout = 100 AED or 25 AED?)
A3. "OTHERS" delivery type in live WT data — no incentive, maps to an existing type, or needs its own rate?
A1. 🔵 AED per trip (flat amount per DT or WT header, regardless of lines) / A2. Each person gets / A3. No Incentive
Rocket
Section A locked. ✅
[TABLE]
 | Answer
A1 | Flat AED per trip (per DT or WT header)
A2 | Each crew member earns the rate individually — Driver + 3 Carpenters on a 25 AED Local DT = 100 AED total payout
A3 | "OTHERS" delivery type = No incentive
Rate fix | PHOTOSHOOT/MARKETING corrected to 25 Local / 30 UPC
[/TABLE]

Section B — Eligibility Logic
5 questions

B1. What's the scope of a complaint's impact — line, invoice, or full DT?
A DT can have multiple invoice lines. If one line has a hard-ineligible complaint (e.g., "Handling Damage-WH"), does it:
🔵 Kill the entire DT — the whole trip becomes ineligible for all crew
🔵 Only affect that line — but since the rate is flat per trip, the trip still pays out in full
🔵 Reduce the payout — the trip is partially penalised in some way (if so, how?)

B2. "RETURN" delivery status appears in the live data but isn't in the eligibility grid. How should it be treated?
🔵 Ineligible — no delivery happened, no incentive
🔵 Eligible — the crew attempted the delivery, still counts
🔵 Exception — goes to supervisor discretion like other flagged cases

B3. Invoice Status = OPEN + Delivery Status = DELIVERED — what's the ruling?
This combination exists in your actual data (DT000838) but isn't defined in the eligibility grid. The grid only pairs OPEN with "Complaint." Should OPEN + DELIVERED be treated as:
🔵 Eligible — delivery was made, invoice being open is a finance matter, not a crew issue
🔵 Ineligible — invoice must be CLOSED to count
🔵 Exception — supervisor reviews these

B4. DT header is CLOSED but some lines inside it are still OPEN — does the DT qualify?
The rule says "DT Status should be in Closed status" — but line statuses can vary within the same DT. Which level gates the incentive?
🔵 DT header only — if the DT is Closed, all crew are eligible (line statuses are secondary)
🔵 All lines must be resolved — the DT only qualifies once every line is Closed/Delivered
🔵 Mixed — DT header gates entry, then line-level eligibility grid is applied per line

B5. For supervisor discretion cases — how does the approval reach the app?
When an exception is flagged, the supervisor needs to mark it Eligible or Ineligible. How does that happen?
🔵 Inside the app — supervisor logs in, sees a queue of pending exceptions, approves/rejects each
🔵 Outside the app — supervisor marks it in a spreadsheet/email, someone uploads or enters the decision
🔵 Not decided yet — needs discussion
B1. Kill the Entire DT if Complaint line has handling damage by warehouse. If Invoice Status is Open and Line status is Complaint then Invoice status must be closed in next day in separate separate DT or WT, then the 1st DT is eligible or else mark supervisor exception / B2 Eligible / B3 Eligible (If any line is markd as complaint then follow the B1 logic/ B4 DT header only / B5 inside the App
Rocket
Section B locked ✅ — with one important new rule captured from B1.
[TABLE]
 | Answer
B1 | Handling Damage-WH on any line → kills entire DT (hard ineligible, no exception). For all other complaint reasons: check if same invoice is closed in a subsequent DT or WT the next day → if yes, 1st DT is eligible; if no, → supervisor exception
B2 | RETURN = Eligible
B3 | OPEN + DELIVERED = Eligible. If any line is complaint → apply B1 logic
B4 | DT header status only gates incentive entry
B5 | Inside the app — supervisor exception queue
[/TABLE]

Before moving to Section C, two quick follow-ups from B1 — this is critical logic and I want to be precise:
B1a. "Next day" — how strict is this?
🔵 Literally the next calendar day (Day+1 only)
🔵 Next working/business day (skips weekends/holidays)
🔵 Within a window — e.g., within 2–3 days
B1b. "Separate DT or WT" — what exactly needs to close?
The system will need to look forward in the data to verify this. Which of these satisfies the condition?
🔵 The same Invoice Number appears on a new DT/WT the next day and its line status is no longer Complaint (Closed/Delivered)
🔵 The same Invoice Number appears on a new DT/WT the next day regardless of how it ends
🔵 Something else (e.g., the WT/DT header just needs to be Closed)
B1c. Does "Refixing (Team)" also kill the entire DT the same way as Handling Damage-WH, or does it follow the "check next day" path?
(Sheet1 listed both as hard-ineligible with NO exception — just confirming that rule still stands.)
B1a. Next working/business day (skips weekends/holidays)( Option to increase the SLA days) / B1b. The same Invoice Number appears on a new DT/WT the next day and its line status is no longer Complaint / B1c. kill the entire DT
Rocket
B1 fully locked. ✅ That's a meaningful piece of forward-looking logic — the app will need to scan future DTs/WT on the next working day before finalising eligibility for complaint lines.
[TABLE]
 | Answer
B1a | Next working/business day (weekends & holidays skipped) — SLA days configurable by admin
B1b | Same Invoice Number on a new DT/WT next working day with line status no longer Complaint
B1c | Refixing (Team) → kills entire DT (same hard ineligible as Handling Damage-WH)
[/TABLE]

Section C — DT vs. WT Conflict Resolution
3 questions

C1. What happens in a tie — same employee, same date, DT rate = WT rate?
Example: Employee has a Local DT (25 AED) and a Local Project Delivery WT (25 AED) on the same date. Both are eligible. Which wins?
🔵 DT always wins in a tie
🔵 WT always wins in a tie
🔵 Both pay out — the one-per-day rule only applies when one is clearly higher

C2. The ineligibility reason is written as "DT exists" for the suppressed document — but what if the WT is the winner?
If WT rate > DT rate and the DT gets suppressed, should the reason recorded against the DT be:
🔵 Still "DT exists" — fixed label regardless of direction
🔵 "WT exists" — the label flips to reflect the actual winner
🔵 A single neutral label — e.g., "Suppressed — duplicate date" for both cases

C3. An exception case is pending supervisor approval, and the same employee also has a WT on that date — what does the app do?
Example: DT has a complaint line flagged as Exception (awaiting supervisor). WT is clean and eligible at 10 AED. DT could be worth 25 AED if approved.
🔵 Hold both — don't process either until the supervisor resolves the exception
🔵 Pay the WT now — process the 10 AED immediately; if DT later gets approved at 25 AED, pay the difference
🔵 Optimistic hold — assume DT will be approved, hold the WT, process DT at 25 AED once confirmed
🔵 Pay the lower now, reconcile at month-end — process WT immediately, adjust at close
c1. DT always wins / c2. Still "DT exists" / c3. Hold Both — don't process either until the supervisor resolves the exception (always DT wins) 
Rocket
Section C locked. ✅ DT is always the dominant document — clean and consistent.
[TABLE]
 | Answer
C1 | DT always wins in a tie
C2 | Suppressed document always labelled "DT exists" regardless of which direction
C3 | Hold both until supervisor resolves — DT takes priority once approved
[/TABLE]

Section D — CRM Cross-Check Logic
4 questions

D1. How is the "1st Delivery Attempt" identified?
When matching CRM complaints back to DT records, the app needs to isolate the first attempt for a given Sales Order + SKU. How should it determine which DT is the 1st attempt?
🔵 Earliest DT Date for that Sales Order + Item combination
🔵 An explicit attempt-number field exists somewhere in the data (if so, which column?)
🔵 Something else — e.g., lowest DT Line ID for that invoice

D2. What is the exact join key between CRM and DT_LINES?
CRM has Sales Order No. (col AB) and DT_LINES has Invoice No. (col AF). Are these the same value, or is there a separate Sales Order field on DT_LINES I should be linking through?
🔵 CRM Sales Order = DT Invoice Number — they're the same field, different labels
🔵 Different fields — there's a separate SO number on DT_LINES (point me to the column)
🔵 Match via Item Number as a secondary key alongside the SO/Invoice

D3. The 0–3 day window — is it driven by the Lead Days column (col BE on CRM = Registration Date − Delivery Date)?
Should the app flag a CRM ticket for cross-check when Lead Days ≤ 3, or is there a different field/logic that defines "Fresh Del (0–3 days)"?
🔵 Yes — Lead Days ≤ 3 is the filter
🔵 No — use the Complaint Sub field (col V on CRM): filter where value = "Complains-Fresh Del (0-3 days)"
🔵 Both — Lead Days ≤ 3 and Sub = "Fresh Del" must both be true

D4. If a supervisor marks a CRM-flagged exception as Ineligible — what happens to any incentive already in a "held" or "provisional" state?
🔵 Zeroed out — incentive is cancelled, nothing is paid
🔵 Clawback — if already provisionally processed, a deduction is raised against the next cycle
🔵 Flagged for Finance — app marks it for manual review rather than auto-adjusting

Section D — CRM Cross-Check Logic - i want to change the intial logic and crm data base report fromat - Logic to be follwed - Upload the Complaint Report every week or 3 days . Filter "During Delivery " created within 0–3 days of delivery. Match theInvoice Number with Invoice No in DT Level Report. Check if the 1st Delivery Attempt is marked as Complaint in DT. If DT = Complaint → Process as per the existing eligibility rules. If Complaint data (crm complints) = Complaint but DT ≠ Complaint (partIcular SO - SKU ): Mark as Exception. Forward to the Delivery Supervisor for review. Supervisor to verify the 1st DT and mark the case as:Eligible, or Ineligible. Update the final eligibility status based on the supervisor's approval. ; Data table to be consdeir is attched the format 
Show more
Rocket
Updated CRM logic and new data format fully captured. ✅
Let me confirm what I've locked in for Section D, then ask the remaining questions specific to the new format:

Section D — Updated & Confirmed Logic
[TABLE]
 | Locked
Upload cadence | Every 3–7 days (configurable by admin)
Filter | Complaint Type = "During Delivery" only
0–3 day window | Created Date within 3 days of delivery
Join key | CRM Invoice Number = DT_LINES Invoice No
If DT = Complaint | Apply existing B1 eligibility rules
If CRM = Complaint, DT ≠ Complaint | Mark Exception → Supervisor queue
New CRM format | PDC ID, Invoice Number, Complaint Type, Header Status, Line Status, SKU, Complaint Reason, Created Date, RTO Number, Ticket Number
[/TABLE]

4 Remaining Questions — New Format Specific
D1. What is the delivery date reference for the 0–3 day calculation?
The new CRM table has Created Date. But what is it subtracted from to get the gap?
🔵 DT Date (col C on DT_LINES) — delivery date pulled from the matched DT record
🔵 A delivery date field exists in the new CRM table — I can see Created Date but no explicit "Delivery Date" column in the format shown
🔵 Something else
And is the 3-day window calendar days or working days (same as the B1 SLA)?

D2. The join — is it Invoice Number alone, or Invoice Number + SKU together?
A single invoice can have multiple SKUs. If only one SKU on that invoice has a CRM complaint:
🔵 Invoice + SKU both must match — only that specific line is flagged as Exception
🔵 Invoice alone — the entire invoice (all SKUs) gets flagged if any SKU has a CRM complaint

D3. PDC-type complaints in the new format — fully excluded from this process?
The new table will contain both "During Delivery" and "PDC" type complaints. PDC appears to be a separate workflow. Should the app:
🔵 Completely ignore PDC rows — filter them out on upload
🔵 Store PDC rows for reference but exclude from incentive cross-check
🔵 PDC has its own separate incentive rule (if so, what is it?)

D4. Supervisor marks a CRM exception as Ineligible — what happens to the held incentive?
(This applies when a DT was held because of a pending CRM exception — Section C3 rule: hold both DT and WT until resolved.)
🔵 Zeroed out — incentive cancelled entirely for that employee on that date
🔵 Falls back to WT — if a WT exists for same date, now process the WT incentive instead
🔵 Flagged for Finance — manual review rather than auto-adjust
D1. consider the creted date from new CRM table and check the invoice no as common in both dt and crm table marked as "During Delivery" only ; D2. Invoice + SKU both must match — only that specific line is flagged as Exception ; D3. Store PDC rows for reference but exclude from incentive cross-check ; D4. Zeroed out — incentive cancelled entirely for that employee on that date

# Application Update Prompt: Incentive Management System
Act as a senior full-stack software engineer. We are building an **Incentive Management Application** designed to calculate and track staff commissions/bonuses. We need to implement a critical UI bug fix alongside two core incentive eligibility and performance reports.

### Modified RBAC & User Management Requirements:
*   **Multi-Admin Support:** System must support multiple Admin users, each with their own secure, unique password credentials.
*   **Super Admin / Admin Control Panel:** A dedicated User Management dashboard accessible only by Admins.
*   **Dynamic Role Assignment:** Admins must have the ability to invite new users, edit existing user profiles, and dynamically change or upgrade/downgrade user roles via a dropdown interface (e.g., changing a "Supervisor" user to an "Admin").
*   **Defined Roles Matrix:** 
    *   *Admin:* Full system access, user management, configuration settings, and data clearing.
    *   *Supervisor:* Read/Write access to all the screen but cannot manage users and setting screen1. (Configure rates & SLA (pre-filled with your policy defaults)..

Popup window is not getting close automatic 
Reports Required Eligible / Not Eligible staff wise
Reports Required DT / WT with  (Eligible / Not Eligible ) staff wise
## 1. CRITICAL BUG FIX: Auto-Closing Popups & Modals
* **Issue:** Popup windows, toast notifications, and confirmation dialogs are NOT closing automatically after submitting or saving data. Users have to perform a hard page refresh to clear them.
* **Fix Requirements:**
  * **State Cleanup on Submit:** Upon receiving a successful API response (`HTTP 200/201`), immediately invoke the modal close function (`closeModal()` / `setIsOpen(false)`).
  * **Explicit Timer Dismissal:** Attach an auto-dismiss timer (3000ms - 4000ms) to all floating toast alerts (`setTimeout(() => setShowToast(false), 3000)`).
  * **DOM Cleanup:** Ensure backdrop overlays fully unmount from the DOM upon action completion so background controls are immediately clickable without refreshing.

---

## 2. Report 1: Staff-Wise Incentive Eligibility Report
* **Objective:** Track which staff members qualify for incentive payouts based on company criteria (attendance, target completion, tenure, performance thresholds, etc.).
* **Key Data Fields to Display:**
  * Staff ID & Full Name
  * Department & Role
  * Eligibility Status (`Eligible` vs. `Not Eligible`)
  * Ineligibility Reason (if applicable: e.g., "Below minimum target", "Attendance threshold missed", "Disciplinary flag")
  * Base Performance Score / Target Achieved %
  * Projected Incentive Amount ($)
* **Filtering & UI Controls:**
  * Eligibility Filter: `All`, `Eligible Only`, `Not Eligible Only`
  * Department / Sub-Department Selector
  * Search Bar (by Staff Name or ID)
  * Export Option (Excel / CSV)

---

## 3. Report 2: DT (Delivery Team) & WT (Workshop Team) Incentive Performance Report
* **Objective:** Detailed incentive calculation breakdown for operational field staff — **Delivery Teams (DT)** (Drivers/Helpers) and **Workshop Teams (WT)** (Carpenters/Joinery Technicians).
* **Key Data Fields to Display:**
  * Staff Member Name & Team Designation (`DT - Delivery Team` / `WT - Workshop Team`)
  * Eligibility Status (`Eligible` / `Not Eligible`)
  * Total Jobs / Deliveries Completed (Period)
  * On-Time Completion Rate (%)
  * Quality / Error-Free Score
  * Calculated Incentive Amount ($)
  * Payout Status (`Pending Approval`, `Approved`, `Disbursed`)
* **Filtering & UI Controls:**
  * Team Selector: `All Teams`, `DT (Delivery Team)`, `WT (Workshop Team)`
  * Eligibility Toggle: `Eligible`, `Not Eligible`
  * Date/Pay Period Filter (Monthly / Quarterly / Custom Date Range)
  * Export Option (Excel / CSV)

---

## 4. Technical Deliverables Required
1. Updated frontend UI state logic ensuring modals and popups close automatically without page refreshes.
2. Database schema updates connecting Staff Profiles, Eligibility Rules, Performance Metrics, and Incentive Calculation Engines.
3. API endpoints:
   - `GET /api/incentives/reports/staff-eligibility`
   - `GET /api/incentives/reports/dt-wt-performance`
4. Two interactive reporting table views with export and filtering capabilities.

Provide the search option with the employee ID / DT No / Delivery date in “Exception Review Queue” option to search the data
Add Employee master table with the following fields “Emp ID / Emp Name / Designation / Incentive(Yes/No)” only when it is “Yes” then only all the incentive calculation should calculate or else it should say “Not Eligible”. This control to be added in all the concern area.

Search fields are not aligned properly going out of screen area

In “Employee View” remove all the name – show only the search field and the details field after the search.
In “Day-wise Trip View” it is showing  the summary data like “2026-07-21 · 3 trips · Payable total 70 AED” in this add the no of employees
In “Staff-Wise Eligibility Report” add “No of Trips”  under “Delivery Tracker” and Work Tracker”

Act as a senior full-stack developer. We need to implement UI layout fixes, logic updates for staff eligibility, enhanced search capabilities, and reporting adjustments in our Incentive Management System.
Please review and execute the following 6 requirements:
---
## 1. UI Bug Fix: Filter Alignment & Overflow Prevention
* **Issue:** On the "Staff-Wise Eligibility Report" screen, the date range filter inputs overflow beyond the right edge of the white card/container, cutting off the text.
* **Fix:** 
  * Wrap the filter container in a responsive flex/grid layout with `flex-wrap: wrap` or a CSS grid layout (`grid-template-columns: repeat(auto-fit, minmax(180px, 1fr))`).
  * Ensure all filter inputs (Search, Status, Roles, Date From, Date To) shrink proportionally and stay within the parent container padding across all screen sizes.
---
## 2. Explanation & Logic Fix: Ineligible Trips vs. Projected Amount Display
* **Issue:** In the Staff-Wise Eligibility Report (3rd row example), a staff member shows 11 Eligible trips, 2 Ineligible trips, and a total payout of 110 AED, while displaying an "Ineligibility Reason".
* **Logic Updates Required:**
  * **Calculation Check:** Ensure that `Projected (AED)` ONLY sums payouts from trips where status = `Eligible`. Verify that ineligible or pending exception trips contribute **0 AED**.
  * **UI Clarity:** If a staff member has mixed trips (both eligible and ineligible), either:
    1. Only display an "Ineligibility Reason" when the overall status is `Not Eligible` or when filtering by ineligible trips.
    2. Add a tooltip or split column showing: *"11 Eligible (110 AED) | 2 Pending Exception (0 AED)"* so users clearly see that the 2 ineligible trips are not being paid out.
---
## 3. Employee Master & Global Incentive Flag ("Incentive: Yes/No")
* **Requirement:** Add an Employee Master configuration control to toggle incentive eligibility per employee.
* **Database Fields Required:**
  * `Emp ID` (Primary Identifier)
  * `Emp Name`
  * `Designation`
  * `Incentive` (`Yes` / `No` boolean flag)
* **Global Rule:** 
  * If `Incentive == "No"`, set the employee's status to **"Not Eligible"** across all calculation engines, reports, views, and queues.
  * Override all trip/job payout calculations to **0 AED** and display the tag **"Not Eligible"** (Reason: "Employee designated as non-incentive eligible in Master").
  * Payout calculations must ONLY run when `Incentive == "Yes"`.
---
## 4. Enhanced Search in "Exception Review Queue"
* **Requirement:** Add flexible multi-field search parameters to the **Exception Review Queue** filter bar.
* **Search Fields Needed:**
  * `Employee ID`
  * `DT No` (Delivery Team / Delivery Tracker Number)
  * `Delivery Date` (Date Picker)
* **Behavior:** Allow users to search by any single field or a combination of these fields to quickly isolate exception records.
---
## 5. UI Cleanup: "Employee View" Refactoring
* **Requirement:** Remove the default long list of all employee names displayed on load in the "Employee View".
* **Updated UI Flow:**
  * On initial page load, display **ONLY** the Search Bar.
  * Hide all employee profile details and data tables initially.
  * Display staff details and trip histories **only after** a search query (by Name or Emp ID) is submitted.
---
## 6. Report Updates
* **A. Day-Wise Trip View Summary Enhancement:**
  * Update the summary header line (e.g., currently reading `2026-07-21 · 3 trips · Payable total 70 AED`).
  * Add the count of unique employees involved: `2026-07-21 · 3 trips · 4 Staff · Payable total 70 AED`.
* **B. Staff-Wise Eligibility Report Enhancement:**
  * Add a new column/metric: **"No. of Trips"** explicitly categorized under **"Delivery Tracker" (DT)** and **"Work Tracker" (WT)** sections to distinguish between field deliveries and workshop tasks.
---
### Deliverables Required:
1. CSS/HTML fix for responsive filter alignments without overflow.
2. Updated calculation controller ignoring pending/ineligible items in total AED amounts.
3. Updated Employee Master database schema and global permission check logic (`Incentive: Yes/No`).
4. Backend API query updates for the Exception Review Queue and Search-only Employee View.
5. Updated reporting views for Day-Wise Trip View and Staff-Wise Eligibility Report.


