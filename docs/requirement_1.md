# Incentive Module – Complete Functional Specification

Based on the Word document and the Excel policy workbook, the incentive module is primarily a 
**Delivery Crew Incentive Management System** 
that calculates, validates, approves, and reports incentives for Drivers and Carpenters involved in 
DT (Delivery Tracker): A Delivery Tracker is a document that contains trip information. Each DT represents a unique trip number for a specific delivery date. A DT is assigned to one driver and up to six carpenters. It also contains the list of invoices tagged to the DT number. The status of each invoice is automatically updated based on the delivery status validated from the items and their delivered quantities associated with that invoice. 
WT (Work Tracker): A Work Tracker contains the trip information, including the assigned driver, assigned carpenters, delivery type, and WT type. It is primarily used to manage and track workforce allocation and trip details. 
[\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true), [\[Incentive...ation.xlsx \| Excel\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7B6CD8F6C1-A1A7-4D06-8DE3-3A49171641D2%7D&file=Incentive%20Policy%20application.xlsx&action=default&mobileredirect=true)

***

# 1. Scope

### Included Employees

The system must calculate incentives for:

* Driver
* Carpenter 1
* Carpenter 2
* Carpenter 3
* Carpenter 4
* Carpenter 5
* Carpenter 6

Each employee assigned to a trip is evaluated individually. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

### Out of Scope

* Warehouse incentive schemes
* Joinery production incentives

Current implementation is only for delivery crew incentives. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 2. Incentive Rate Structure

## Rate Type

The incentive is:

* Flat AED amount
* Per DT/WT Header
* Not per invoice line
* Not per quantity
* Not percentage based

Every crew member receives the full incentive amount individually. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

### Example

If:

* DT = Local
* Incentive = AED 25
* Crew = 1 Driver + 3 Carpenters

Then:

| Employee    | Incentive |
| ----------- | --------- |
| Driver      | 25        |
| Carpenter 1 | 25        |
| Carpenter 2 | 25        |
| Carpenter 3 | 25        |

Total payout = AED 100. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## Incentive Rate Matrix

| Document | Delivery Type                  | Purpose            | Local | UPC |
| -------- | ------------------------------ | ------------------ | ----- | --- |
| DT       | Customer Place                 | Fresh Delivery     | 25    | 30  |
| WT       | Project Del.-IE                | Project Delivery   | 25    | 30  |
| WT       | Item Dropping / Extra Manpower | Support Delivery   | 10    | 15  |
| WT       | STN                            | Stock Transfer     | 10    | 15  |
| WT       | Complaint-PDC                  | Complaint Service  | 10    | 15  |
| WT       | Photoshoot / Marketing         | Marketing Activity | 25    | 30  |

"OTHERS" delivery type receives **no incentive**. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true), [\[Incentive...pplication \| Excel\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7B6CD8F6C1-A1A7-4D06-8DE3-3A49171641D2%7D&file=Incentive%20Policy%20application.xlsx&action=default&mobileredirect=true)

***

# 3. Employee Master Control

The application must have an Employee Master table.

## Fields

| Field              |
| ------------------ |
| Employee ID        |
| Employee Name      |
| Designation        |
| Incentive (Yes/No) |

 [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

## Global Rule

If Incentive = "No":

* Employee immediately becomes Not Eligible.
* Incentive calculation = 0 AED.
* Employee excluded from all incentive engines.
* Reports must show:
  * Status = Not Eligible
  * Reason = Employee designated as non-incentive eligible.

This rule overrides everything else. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 4. DT Eligibility Logic

## DT Status Requirement

DT must be:

```text
CLOSED
```

Only closed DTs enter incentive processing. [\[Incentive...pplication \| Excel\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7B6CD8F6C1-A1A7-4D06-8DE3-3A49171641D2%7D&file=Incentive%20Policy%20application.xlsx&action=default&mobileredirect=true)

***

## Delivery Status Rules

### Eligible

| Status           |
| ---------------- |
| DELIVERED        |
| RETURN           |
| OPEN + DELIVERED |

RETURN is considered eligible because delivery effort occurred. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 5. Complaint Logic

This is the most important business process.

***

## Hard Ineligible Complaints

If any invoice line contains:

### Handling Damage-WH

OR

### Refixing (Team)

Then

✅ Entire DT becomes Ineligible.

No exception.

No supervisor review.

No incentive payable.

All crew lose incentive for that DT. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true), [\[Incentive...pplication \| Excel\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7B6CD8F6C1-A1A7-4D06-8DE3-3A49171641D2%7D&file=Incentive%20Policy%20application.xlsx&action=default&mobileredirect=true)

***

## Conditional Complaint Types

Examples:

* After Use Damage
* Inspection
* Supplier Packing Issues
* Supplier Quality Issues
* Wall Mounting
* Wrong Collection
* Warehouse Repack
* Refixing (Cust)
* Picture & Content Issues
* Showroom Display Issues

These follow the next-working-day validation process. [\[Incentive...pplication \| Excel\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7B6CD8F6C1-A1A7-4D06-8DE3-3A49171641D2%7D&file=Incentive%20Policy%20application.xlsx&action=default&mobileredirect=true)

***

## Next Working Day Rule

For complaint invoices:

System checks whether the same invoice appears in:

* New DT
  OR
* New WT

on the next working day.

Weekends and holidays are skipped- (Sunday ).

SLA days must be configurable by Admin. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

### If Invoice Reappears

AND

Complaint status is resolved

AND

Line is no longer complaint

→ Original DT remains Eligible. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

### If Invoice Not Resolved

→ Create Exception Case.

→ Send to Supervisor Review Queue. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 6. Supervisor Exception Workflow

All exception cases flow to a Supervisor Queue.

Supervisor can mark with remarks :

* Eligible
* Ineligible
Post supervisor discretion all the expiation must go for Manger review , post Manager – approval / rejection Decision must update final incentive outcome.
For Manager role – Option for bulk approval/ rejection  must be there
 [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***
## Supervisor Reviews
Typical cases:
* Complaint exists but not resolved
* CRM complaint mismatch (Match theInvoice Number with  Invoice No in DT Level Report.
Check if the 1st Delivery Attempt is marked as Complaint in DT.
If DT = Complaint → Process as per the existing eligibility rules.
If Complaint data (crm complaints) = Complaint but DT ≠ Complaint (partIcular SO - SKU ): Mark as Exception.
* Customer issue complaints
* Delivery crew issue complaints [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 7. CRM Complaint Validation

This is the post-delivery quality control mechanism.

***

## Complaint Upload

Complaint report uploaded:

* Every 3 days
  OR
* Weekly

Configurable by Admin. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## Filter Conditions

Only consider:

```text
Complaint Type = During Delivery
```

Ignore other CRM complaint types during incentive assessment. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## Matching Logic

Match:

```text
CRM- Invoice Number
=
DT- Invoice Number
```

AND

```text
SKU
=
SKU
```

Both must match. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## CRM Outcome Logic

### Scenario 1

CRM Complaint = Yes

DT Complaint = Yes

Result:

Apply existing DT eligibility rules. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

### Scenario 2

CRM Complaint = Yes

DT Complaint = No

Result:

* Mark Exception
* Send to Supervisor Review [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

### Scenario 3

Supervisor marks Ineligible

Result:

* Incentive becomes 0 AED
* No payout [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## PDC Complaints

PDC complaints:

* Stored in database
* Available for reporting
* Excluded from incentive eligibility engine [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 8. DT vs WT Conflict Resolution

## Rule

One employee may receive only:

````text
ONE incentive per work date
```
---

## Comparison Logic

If employee has:

- DT incentive
- WT incentive

on same day

System compares both.

Higher value wins. 

---

## Tie Scenario

If:

DT = 25

WT = 25

DT always wins. 

---

## Losing Record

Suppressed record becomes:

```text
Ineligible
Reason = DT Exists
````
Apart form above if Employee has more than 1 WT at same delivery date then consider the higher amount to be eligible , no multiple counting ,

1 WT – XYZ – Local – then 10 
1 WT- ABC- Upcontry then -15 
-Same employee ID , then eligible for ABC with amount 15 , XYZ must be maked not pay . 

Always use same reason. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## Pending Exception Scenario

If DT awaits supervisor review:

* Hold DT
* Hold WT

No processing until decision.

After approval, DT takes priority. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 9. Final Incentive Calculation Flow

```text
Load Employee Master

↓

Incentive Flag = Yes ?

No → Not Eligible

Yes →

Check DT Status

↓

Apply Eligibility Rules

↓

Apply Complaint Rules

↓

Apply CRM Cross Check

↓

Supervisor Review (if needed)

↓

DT vs WT Comparison

↓

Select Final Incentive

↓

Generate Payroll Record
```

***

# 10. User Roles

## Admin

Can:

* Manage users
* Configure rates
* Configure SLA
* Manage settings
* Add/edit employees
* Clear data
* Full system access

 [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## Supervisor

Can:

* View all screens
* Review exceptions
* Approve eligibility
* Reject eligibility

Cannot:

* Manage users
* Change settings

 [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

# 11. Mandatory Reports

## A. Staff-Wise Eligibility Report

Must show:

* Employee ID
* Employee Name
* Designation
* Eligibility Status
* Reason
* DT Trips
* WT Trips
* Total Eligible Trips
* Total Ineligible Trips
* Projected Incentive Amount

Only eligible trips contribute to AED totals. [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## B. DT / WT Performance Report

Must show:

* Employee Name
* DT or WT
* Eligible/Not Eligible
* Number of Jobs
* On Time %
* Quality Score
* Incentive AED
* Payment Status

 [\[Prompt she...odule.docx \| Word\]](https://lalsgroup-my.sharepoint.com/personal/karthikeyan_s_lalsgroup_com/_layouts/15/Doc.aspx?sourcedoc=%7BB940F2A2-8560-49DC-B62B-74A05BD736DA%7D&file=Prompt%20sheet%20for%20Incentive%20module.docx&action=default&mobileredirect=true)

***

## C. Day-wise Trip Report

Header should display:

````text
2026-07-21 · 3 Trips · 4 Staff · Payable Total 70 AED
```

---

## D. Exception Review Queue

Search by:

- Employee ID
- DT No
- Delivery Date

Any combination should work. 

---

# 12. Key Business Rules Summary

1. DT must be Closed.
2. Incentive is flat rate per trip.
3. Each crew member gets full incentive amount.
4. Employee Master incentive flag controls eligibility globally.
5. Handling Damage-WH = full DT ineligible.
6. Refixing (Team) = full DT ineligible.
7. RETURN status is eligible.
8. OPEN + DELIVERED is eligible.
9. Complaint invoices must be resolved on next working day or go to Supervisor.
10. CRM "During Delivery" complaints must be cross-checked.
11. CRM Invoice + SKU matching required.
12. Only one incentive per employee per date.
13. DT wins ties.
14. Lower document marked "DT Exists".
15. All exception decisions are supervisor controlled.
16. PDC complaints are stored but excluded from incentive validation.
17. Ineligible records always pay 0 AED. 

This is effectively the complete business specification needed for a developer to build the delivery incentive module end-to-end.
````
