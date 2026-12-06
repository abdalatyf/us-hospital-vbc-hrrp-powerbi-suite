# SPEC.md — Hospital Operations, Clinical Quality & CMS HRRP Readmissions Suite
**Topic 2.3 🏆 Primary Portfolio Project #1** · **100% Real Public US Hospital Data (`0` Synthetic Rows)**

1. **Star Schema #1 (`Fact_CMS_HRRP`) — Grain & Dimensions:**
   - **Declared Grain:** 1 row per **Medicare Facility × CMS HRRP Condition** (`18,330` rows = `3,055` US hospitals × `6` conditions; primary key: `(Facility_ID, Measure_Name)`).
   - **Dimensions (Single-Direction `Dim (1) → Fact (*)`):** `Dim_Facility` (`Facility_ID`, `Facility_Name`, `State`, `Jurisdiction_Type`) and `Dim_CMS_Condition` (`Measure_Name`, `Condition_Short_Name`, `Clinical_Domain`).
2. **Star Schema #2 (`Fact_Hospital_Encounters`) — Grain & Dimensions:**
   - **Declared Grain:** 1 row per **Inpatient Hospital Encounter** (`101,766` rows across `71,518` unique patients; primary key: `encounter_id`).
   - **Dimensions (Single-Direction `Dim (1) → Fact (*)`):** `Dim_Admission_Type`, `Dim_Discharge_Disposition`, `Dim_Admission_Source` (all mapped from `IDS_mapping.csv`), `Dim_Primary_Diagnosis` (mapped from `diag_1` into ICD-9 clinical groups — zero secondary-diagnosis fan-out!), `Dim_A1C_Stage`, `Dim_Glucose_Stage`, and `Dim_Age_Bracket`.
3. **Decoupled Dual-Star Boundary (Zero Fabricated Joins):**
   - `Fact_CMS_HRRP` (`07/01/2021–06/30/2024`, hospital-level Medicare benchmarks) and `Fact_Hospital_Encounters` (`1999–2008`, encounter-level UCI 130-US Hospitals) live in the same Power BI semantic model as **two independent Star Schemas** with **zero** synthetic hospital IDs, **zero** fabricated calendar dates, and **zero** bidirectional cross-filters.
4. **CMS-Aligned Eligible Denominator Exclusions (`Fact_Hospital_Encounters`):**
   - Retain all `101,766` encounters in `Fact_Hospital_Encounters` so operational KPIs (`Total Admissions`, `ALOS`, `GMLOS`, `In-Hospital Mortality Rate %`) remain exact.
   - Add binary flag `Is_Eligible_Index` (`0` for Expired `discharge_disposition_id IN (11, 19, 20, 21)` [`1,652`], Hospice `IN (13, 14)` [`771`], Short-Term Hospital Transfer `= 2` [`2,128`]; `1` otherwise → **`97,215` eligible index encounters**).
   - Add `Is_Readmitted_30d` (`1` when `readmitted = '<30'` AND `Is_Eligible_Index = 1`, else `0`) and `Is_First_Patient_Encounter` (`1` for the earliest `encounter_id` per `patient_nbr` [`71,518` unique patients], else `0`) for patient-level sensitivity checks.
5. **CMS Suppressed / Non-Numeric Value Hygiene (`Fact_CMS_HRRP`):**
   - Coerce `'Not Available'` and `'Too Few to Report'` in numeric CMS fields (`Number of Discharges`, `Excess Readmission Ratio`, `Predicted Readmission Rate`, `Expected Readmission Rate`, `Number of Readmissions`) to **SQL `NULL` / Power BI `BLANK`** (never `0` or imputed `1.0`).
   - Preserve raw `Footnote` and add `Is_Scored_ERR` (`1` when `Excess_Readmission_Ratio IS NOT NULL` → `11,720` scored pairs; `0` otherwise → `6,610` suppressed pairs) and `Is_Penalized_ERR` (`1` when `Excess_Readmission_Ratio > 1.0` → `5,643` penalized pairs; `0` otherwise).
6. **Core VBC & Clinical Quality DAX Invariants:**
   - **CMS HRRP:** `CMS Penalized Pair Rate % = DIVIDE([CMS Penalized Pairs], [CMS Scored Pairs], 0)` (`48.15%`); **`CMS Median ERR`** across all `11,720` `Is_Scored_ERR = 1` pairs (`0.9973`) is the primary unbiased ERR KPI because `3,683` scored pairs (`82.5%` of Hip/Knee) have `Number_of_Discharges = NULL` due to CMS `<11` readmission small-cell MNAR suppression. `CMS Uncensored Discharge-Weighted ERR` (`n = 8,037` uncensored pairs) is restricted strictly to a secondary tooltip with a CMS `<11` suppression caveat — never treating unweighted `AVERAGE(ERR)` as a pooled O/E ratio. `CMS Scored Hospital Coverage % = DIVIDE([CMS Scored Pairs], [CMS Total Hospitals], 0)` surfaces scored facility coverage when slicing by condition.
   - **UCI Encounters:** `ALOS (Days) = AVERAGE(Fact_Hospital_Encounters[time_in_hospital])` (`4.3960 d`); `GMLOS (Days) = CALCULATE(EXP(AVERAGEX(Fact_Hospital_Encounters, LN(Fact_Hospital_Encounters[time_in_hospital]))), Fact_Hospital_Encounters[time_in_hospital] > 0)` (`3.4735 d`); `30-Day Readmission Rate % = DIVIDE([Eligible 30d Readmissions], [Eligible Index Admissions], 0)`.
7. **Ordered Clinical Staging (`Sort by Column`):**
   - Ordinal clinical dimensions carry explicit integer `Sort_Order` keys bound via Power BI **`Sort by Column`**:
     - `Dim_A1C_Stage`: `1=Not Tested`, `2=Norm`, `3=>7`, `4=>8`
     - `Dim_Glucose_Stage`: `1=Not Tested`, `2=Norm`, `3=>200`, `4=>300`
     - `Dim_Age_Bracket`: `1=[0-10)` … `10=[90-100)`
   - Nominal categories (`State`, `Primary Diagnosis Group`, `Condition`) sort descending by risk/volume metric.
8. **3-Page Executive Power BI UX Blueprint & Audience Hierarchy:**
   - **Page 1 — C-Suite National CMS HRRP Benchmark Scorecard:** KPI cards (`3,055` Hospitals / `Scored Hospital Coverage %` when sliced by condition, `11,720` Scored Pairs, `5,643` Penalized Pairs, `48.15%` Penalty Rate, `Median ERR 0.9973`), 6-Condition Penalty Rate % Zero-Baseline Bar Chart (with `50%` reference line & `Median ERR` labels), and **State Ranking Table** (`Highest Penalty` vs. `Lowest Penalty Benchmark` sections across `51` jurisdictions).
   - **Page 2 — CMO Clinical Quality & Readmission Drivers:** KPI cards (`101,766` Total Stays, `97,215` Eligible Index Stays, `ALOS 4.40 d` vs. `GMLOS 3.47 d`, `Eligible 30-Day Readmission Rate %`), Ordered `A1C` / `Glucose` / `Age` Staging Charts, Primary Diagnosis & Discharge Disposition Readmission Matrix.
   - **Page 3 — Care Management Encounter Drill-Through:** Patient-level encounter table (`encounter_id`, `patient_nbr`, `Age_Bracket`, `Primary_Diagnosis_Group`, `A1C_Stage`, `time_in_hospital`, `num_medications`, `Is_Readmitted_30d`) for post-discharge outreach.
9. **Visual Integrity, Conditional Formatting & Drill-Through Contract:**
   - **Zero-Baseline Rule:** All bar/column charts start at `0` (no truncated axes).
   - **Non-Overlapping Colorblind-Safe `ERR` Formatting (Aligned with `Is_Penalized_ERR`):** `<= 1.0000` Blue (`#1B6CA8` — Unpenalized / Outperforming), `1.0001 – 1.1000` Amber (`#D97706` — Moderate Penalty), `> 1.1000` Vermilion Orange (`#D95F02` — Severe HRRP Penalty Risk).
   - **Drill-Through:** Triggered from Page 2 (`Dim_Primary_Diagnosis[Primary_Diagnosis_Group]` & `Dim_Age_Bracket[Age_Bracket]`) → Page 3 with **`Keep all filters = On`**.
10. **Privacy, Data Integrity & Methodological Limitations:**
    - 100% public de-identified US hospital data (zero HIPAA PHI, zero synthetic rows, zero fabricated claim dollars).
    - `README.md` includes a dedicated **`Clinical Assumptions & Methodological Limitations`** section citing Strack et al. (2014, *BioMed Research International*) + CMS `data.cms.gov` (`9n3s-kdb3`), explicitly documenting: (a) ICD-9 (`1999–2008`) vs. FY 2026 ICD-10 CMS HRRP era gap, (b) CMS `<11` readmission small-cell MNAR suppression (`3,683 / 11,720` scored pairs have `Number_of_Discharges = NULL`), (c) repeat `patient_nbr` clustering (`101,766` stays / `71,518` patients), (d) UCI `readmitted='<30'` includes all-cause readmissions (not strictly CMS planned-procedure-excluded unplanned readmissions), and (e) absence of financial/claim dollar columns.
