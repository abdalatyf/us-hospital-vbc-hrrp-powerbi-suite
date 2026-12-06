# US Hospital Operations, CMS HRRP Quality & 30-Day Readmissions BI Suite

[![CI](https://github.com/abdalatyf/us-hospital-vbc-hrrp-powerbi-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/abdalatyf/us-hospital-vbc-hrrp-powerbi-suite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Author:** [Abdalatyf Ahmed](https://abdalatyf.com) — Healthcare Data Analyst & Clinical Biostatistician  
**Architecture:** Power BI Project (`.pbip` / `TMDL` / `PBIR`, `0` Schema Errors) · Decoupled Dual Kimball Star Schemas (`SQLite` + CSV) · Russo & Ferrari `DAX` · `100%` Real Public US Hospital Data (**`0` Synthetic Rows · `0` Fabricated Dollars/Dates**)

---

## Executive Summary & Verified Real-Cohort Findings (`20/20` Pytest Passed)

This end-to-end clinical Business Intelligence and Value-Based Care (VBC) suite unifies two globally recognized, 100% real US hospital datasets in a single Power BI semantic model (`compatibilityLevel: 1702`) with **9 strictly single-direction (`Dim 1 → Fact *`) relationships** and zero cross-star chasm traps:

| Domain | Metric | Verified Value | Clinical & VBC Significance |
| :--- | :--- | ---: | :--- |
| **CMS FY 2026 HRRP** | Unique US Medicare Hospitals | **3,055** | All 50 US states + DC (`51` jurisdictions; `07/01/2021–06/30/2024`) |
| **CMS FY 2026 HRRP** | Scored Facility × Condition Pairs | **11,720 / 18,330** | `6,610` suppressed pairs preserved as `NULL`/`BLANK()` (never coerced to `0`) |
| **CMS FY 2026 HRRP** | Penalized Pairs (`ERR > 1.0000`) | **5,643 (48.15%)** | Nearly half of scored US hospital-condition pairs face Medicare DRG reductions; **`1,016` (`18.00%`)** are severe (`ERR > 1.1000`) |
| **CMS FY 2026 HRRP** | Primary Unbiased `CMS Median ERR` | **0.9973** | Range `0.4698–1.6297`; immune to CMS `<11` readmission small-cell MNAR discharge suppression (`3,683` pairs; `82.5%` of Hip/Knee) |
| **UCI 130-US Hospitals** | CMS-Eligible Index Admissions | **97,215 / 101,766** | Excludes `1,652` Expired (`1.62%` mortality), `771` Hospice, and `2,128` Short-Term Transfers |
| **UCI 130-US Hospitals** | Eligible 30-Day Readmission Rate | **11.29%** (`10,972`) | Raw denominator (`11.16%`) understates risk; first-encounter patient sensitivity (`71,518` patients) = **`8.86%`** |
| **UCI 130-US Hospitals** | Inpatient Stay Skewness (`ALOS` vs. `GMLOS`) | **4.40 d vs. 3.47 d** | Classic positive skew (`GMLOS < ALOS`); `GMLOS` outer-guarded via `Time_In_Hospital > 0` |

---

## Native Power BI Desktop 3-Page Executive Suite (`1920 × 1080`)

### Page 1 — Executive CMS HRRP Scorecard (`3,055` US Medicare Hospitals · `51` Jurisdictions)
![Page 1 — Executive CMS HRRP Scorecard](screenshots/page1_cms_hrrp_scorecard.png)

### Page 2 — Clinical Quality, `ALOS` vs. `GMLOS` & Ordered Glycemic Stratification (`N = 101,766` Encounters)
![Page 2 — Clinical Quality & Readmissions](screenshots/page2_clinical_quality_readmissions.png)

### Page 3 — 72-Hour Post-Discharge Patient Cohort Drill-Through (`Keep all filters = On`)
![Page 3 — Patient Cohort Drill-Through](screenshots/page3_patient_cohort_drillthrough.png)

---

## Architecture — Two Decoupled Kimball Star Schemas

Per [SPEC.md](SPEC.md), `Fact_CMS_HRRP` (`Facility × Condition`, FY 2026 ICD-10 Medicare FFS) and `Fact_Hospital_Encounters` (`Encounter_ID`, `1999–2008` ICD-9 diabetic stays) live cleanly as **two independent Star Schemas** (`0` bidirectional filters, `0` synthetic bridge joins, `decimal` fixed-point precision):

- **Star Schema 1 (`Fact_CMS_HRRP`):** `Dim_Facility`, `Dim_CMS_Condition`
- **Star Schema 2 (`Fact_Hospital_Encounters`):** `Dim_Admission_Type`, `Dim_Discharge_Disposition`, `Dim_Admission_Source`, `Dim_Primary_Diagnosis` (principal ICD-9 group — zero secondary-diagnosis fan-out), `Dim_A1C_Stage`, `Dim_Glucose_Stage`, and `Dim_Age_Bracket` (ordinal `Sort_Order` keys bound via Power BI `Sort by Column`).
- **Interactive HTML Design Prototype:** [`design_prototype/Hospital_VBC_Readmissions_360_Prototype.html`](design_prototype/Hospital_VBC_Readmissions_360_Prototype.html) (live browser preview available on [abdalatyf.com](https://abdalatyf.com/demos/hospital_vbc_360.html)).

---

## Clinical Assumptions & Methodological Limitations

1. **Primary Data Sources & Citations:**
   - **CMS FY 2026 HRRP:** Centers for Medicare & Medicaid Services Provider Data Catalog, Dataset ID [`9n3s-kdb3`](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) (US Federal Public Domain; `07/01/2021–06/30/2024`).
   - **UCI Diabetes 130-US Hospitals:** Strack B, DeShazo JP, Gennings C, Olmo JL, Ventura S, Cios KJ, Clore JN. *Impact of HbA1c Measurement on Hospital Readmission Rates: Analysis of 70,000 Clinical Database Patient Records*. **BioMed Research International**. 2014;2014:781670. doi:10.1155/2014/781670 (CC BY 4.0).
2. **CMS `<11` Small-Cell MNAR Suppression Bias (`3,683 / 11,720` Scored Pairs):** CMS suppresses `Number_of_Discharges` (`NULL`) whenever 3-year readmissions are `< 11` (`82.5%` of scored Hip/Knee Arthroplasty pairs and `58.7%` of CABG pairs). Computing discharge-weighted `ERR` strictly on non-null rows (`n = 8,037`) selectively excludes low-readmission outperforming hospitals and biases weighted `ERR` upward (e.g., Colorado Hip/Knee `Median ERR = 0.9208` vs. censored `Weighted ERR = 1.3302`). Accordingly, `[CMS Median ERR]` across all `11,720` scored pairs is the primary Page 1 KPI, while uncensored discharge-weighted `ERR` is restricted to a secondary tooltip with an explicit suppression caveat.
3. **Temporal & Coding-System Separation (`ICD-9` vs. `ICD-10`):** UCI encounters (`1999–2008`, `ICD-9-CM`) and CMS FY 2026 HRRP (`2021–2024`, `ICD-10-CM/PCS`) are intentionally decoupled and never joined.
4. **Within-Patient Clustering (`101,766` Stays / `71,518` Patients):** High-utilizer patients contribute multiple encounters; `[First-Encounter 30-Day Readmission Rate %]` (`8.86%`) provides a patient-level independence sensitivity check alongside encounter-level hospital operations (`11.29%`).
5. **All-Cause vs. Planned-Procedure-Excluded Readmissions:** UCI's `readmitted = '<30'` captures all-cause 30-day readmissions without a CMS planned-procedure flag; excluding Expired, Hospice, and Short-Term Transfer stays aligns the denominator while transparently documenting numerator scope.

---

## Reproducibility & Automated Verification

```bash
pip install -r requirements.txt

# 1. Build SQLite 3 Star Schema warehouse & 11 Power BI CSV tables
python etl/build_star_schema.py

# 2. Run full 20-test clinical data & PBIP/TMDL/PBIR integrity suite
pytest -v test_boss_project.py test_pbip_integrity.py
```

To explore the native dashboard in **Power BI Desktop**, enable the `.pbip`, `TMDL`, and `PBIR` Preview Features, open `powerbi/Hospital_VBC_Readmissions_360.pbip`, and click **Refresh**.
