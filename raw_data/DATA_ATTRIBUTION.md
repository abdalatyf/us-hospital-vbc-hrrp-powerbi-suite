# Dataset Attribution & Verified Staging Audit — Topic 2.3 Primary Portfolio Project #1

All datasets staged in `Track_02_Milestones/Topic_2_3/project/raw_data/` are **100% real, public, de-identified US hospital records** with **zero synthetic rows and zero fabricated financial or date columns**.

---

## 1. Official CMS FY 2026 Hospital Readmissions Reduction Program (`cms_hrrp_fy2026.csv`)
- **Primary Source:** Centers for Medicare & Medicaid Services (CMS) Provider Data Catalog — Dataset ID [`9n3s-kdb3`](https://data.cms.gov/provider-data/dataset/9n3s-kdb3) (`FY_2026_Hospital_Readmissions_Reduction_Program_Hospital.csv`)
- **Archival Retrieval Mirror:** Public US Gov open-data CSV (`raw.githubusercontent.com/pmpknface-jamie-t/Hospital-Readmissions-Analysis/main/data/FY_2026_Hospital_Readmissions_Reduction_Program_Hospital.csv`, `2,050,133` bytes)
- **License / Terms:** US Federal Government Public Domain (`data.cms.gov`)
- **Measurement Period:** `07/01/2021` to `06/30/2024`
- **Verified Programmatic Audit:**
  - **Rows × Columns:** `18,330 × 12` (`3,055` unique US Medicare acute-care facilities across `51` jurisdictions: 50 states + DC)
  - **6 Official CMS Conditions:** `READM-30-AMI-HRRP`, `READM-30-CABG-HRRP`, `READM-30-COPD-HRRP`, `READM-30-HF-HRRP`, `READM-30-HIP-KNEE-HRRP`, `READM-30-PN-HRRP`
  - **Risk-Adjusted Benchmark (`Excess Readmission Ratio`, `ERR` = Predicted / Expected):** `11,720` scored facility-condition pairs (`min = 0.4698`, `median = 0.9973`, `max = 1.6297`; **`5,643` penalized pairs (`48.15%`) with `ERR > 1.000`**; remaining pairs suppressed per CMS `'Not Available'`/`'Too Few to Report'` footnote rules).

---

## 2. UCI Diabetes 130-US Hospitals Inpatient Encounters (`diabetic_data.csv` & `IDS_mapping.csv`)
- **Primary Source:** UCI Machine Learning Repository — Dataset ID [`#296`](https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999-2008) (`archive.ics.uci.edu/static/public/296/diabetes+130-us+hospitals+for+years+1999-2008.zip`, `3,170,254` bytes)
- **Scientific Citation:** Strack B, DeShazo JP, Gennings C, Olmo JL, Ventura S, Cios KJ, Clore JN. *Impact of HbA1c Measurement on Hospital Readmission Rates: Analysis of 70,000 Clinical Database Patient Records*. **BioMed Research International**. 2014;2014:781670. doi:10.1155/2014/781670
- **License / Terms:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Verified Programmatic Audit:**
  - **Rows × Columns:** `101,766 × 50` real US inpatient encounters (`19,159,383` bytes) representing `71,518` unique patients across 130 US hospitals (`1999–2008`), plus `IDS_mapping.csv` (`2,547` bytes, `68` lookup lines for `admission_type_id`, `discharge_disposition_id`, and `admission_source_id`).
  - **Inpatient Stay Skewness (`time_in_hospital`, range `1–14` days):** **`ALOS = 4.3960 d`** vs. **`GMLOS = 3.4735 d`**
  - **30-Day Readmission Target (`readmitted`):** `<30`: `11,357` (`11.16%` raw), `>30`: `35,545`, `NO`: `54,864`
  - **CMS-Aligned Denominator Exclusions (`discharge_disposition_id`):** Expired (`11, 19, 20, 21`): `1,652` encounters · Hospice (`13, 14`): `771` encounters · Short-Term Hospital Transfer (`2`): `2,128` encounters
  - **Ordered Clinical Biomarker Stages (`Sort by Column`):**
    - `A1Cresult`: Not Tested (`84,748`), `Norm` (`4,990`), `>7` (`3,812`), `>8` (`8,216`)
    - `max_glu_serum`: Not Tested (`96,420`), `Norm` (`2,597`), `>200` (`1,485`), `>300` (`1,264`)
