# `Hospital_VBC_Readmissions_360` — 1920 × 1080 Power BI Design Specification

> **Purpose:** Pixel-exact visual & semantic blueprint for Stage 2's `.pbip` (TMDL + PBIR) Power BI Desktop build, verified in Stage 1 via [`Hospital_VBC_Readmissions_360_Prototype.html`](Hospital_VBC_Readmissions_360_Prototype.html).

---

## 1. Canvas, Grid & Colorblind-Safe Theme Standards
- **Canvas Size:** `1920 × 1080` px (`16:9` Full HD Studio Canvas)
- **Outer Margin:** `24 px` (`x: 24..1896`, `y: 24..1056`) · **Gutter:** `20 px`
- **Background:** `#F8FAFC` · **Visual Card Fill:** `#FFFFFF` · **Border:** `1px solid #E2E8F0`, `8px` corner radius
- **Typography Scale (`Segoe UI`):**
  - Page Header: `20pt Bold` (`#0F172A`)
  - KPI Callout: `32pt Bold` (`#0F172A`)
  - Visual Title: `15pt Semibold` (`#0F172A`)
  - Axis / Table Body Labels: `12pt Regular` (`#334155`)
- **Colorblind-Safe Clinical Palette (Aligned with `Is_Penalized_ERR`):**
  - Unpenalized / Outperforming (`ERR <= 1.0000`): `#1B6CA8` (Clinical Blue)
  - Moderate Penalty (`1.0001 <= ERR <= 1.1000`): `#D97706` (Amber)
  - Severe Penalty (`ERR > 1.1000`): `#D95F02` (Vermilion Orange)
  - Secondary Clinical / Neutral Series: `#0F766E` (Teal) / `#64748B` (Slate)

---

## 2. Page 1 — `Executive CMS HRRP Scorecard` (`Fact_CMS_HRRP`)
**Audience:** CEO / CFO / CMO · **Grain:** `18,330` Facility × Condition pairs (`3,055` US hospitals across `51` jurisdictions)

| Visual ID | Type | Position `(x, y, w, h)` | Exact Field Wells & Measures | Visual Rules |
|---|---|---|---|---|
| `p1_header` | Textbox + Slicer | `(24, 20, 1872, 72)` | Title + `Dim_CMS_Condition[Condition_Short_Name]` Horizontal Tile Slicer | Single-select optional; `All` default |
| `p1_kpi_1` | Card | `(24, 112, 358, 128)` | `[CMS Total Hospitals]` (`3,055` overall) / `[CMS Scored Hospital Coverage %]` when sliced by condition | Top accent `#1B6CA8` |
| `p1_kpi_2` | Card | `(402, 112, 358, 128)` | `[CMS Scored Pairs]` (`11,720`) | Top accent `#0F766E` |
| `p1_kpi_3` | Card | `(780, 112, 358, 128)` | `[CMS Penalized Pairs (ERR > 1.0)]` (`5,643`) | Top accent `#D95F02` |
| `p1_kpi_4` | Card | `(1158, 112, 358, 128)` | `[CMS Penalized Pair Rate %]` (`48.15%`) | Top accent `#64748B` |
| `p1_kpi_5` | Card | `(1536, 112, 360, 128)` | `[CMS Median ERR]` (`0.9973`, `n = 11,720`) + `[CMS Uncensored Discharge-Weighted ERR]` tooltip (`n = 8,037`, CMS `<11` MNAR note) | Conditional color: `<=1.0000` `#1B6CA8`, `1.0001–1.1000` `#D97706`, `>1.1000` `#D95F02` |
| `p1_cond_bar` | Clustered Bar Chart | `(24, 260, 1080, 776)` | Y: `Dim_CMS_Condition[Condition_Short_Name]`; X: `[CMS Penalized Pair Rate %]`; Data Label: `[CMS Median ERR]`; Tooltip: `[CMS Uncensored Discharge-Weighted ERR]` | **X-Axis Min = `0%`, Max = `100%`**; `50%` constant reference line; uniform clinical bar fill (`#1B6CA8` <50%, `#D95F02` >=50%) + `Median ERR` badge colored by Medicare penalty rule |
| `p1_state_tbl` | Table | `(1124, 260, 772, 776)` | `Dim_Facility[State]`, `[CMS Total Hospitals]`, `[CMS Scored Pairs]`, `[CMS Penalized Pair Rate %]`, `[CMS Median ERR]`; Tooltip: `[CMS Uncensored Discharge-Weighted ERR]` | Clear `Highest Penalty` vs. `Lowest Penalty Benchmark` sections; non-overlapping `ERR` rules: `<=1.0000` `#1B6CA8`, `1.0001–1.1000` `#D97706`, `>1.1000` `#D95F02` (zero `N/A` states) |

---

## 3. Page 2 — `Clinical Quality & Readmissions` (`Fact_Hospital_Encounters`)
**Audience:** CMO / Quality & Care Management · **Grain:** `101,766` inpatient encounters (`97,215` CMS-eligible index stays)

| Visual ID | Type | Position `(x, y, w, h)` | Exact Field Wells & Measures | Visual Rules |
|---|---|---|---|---|
| `p2_kpi_1` | Card | `(24, 112, 358, 128)` | `[Total Inpatient Encounters]` (`101,766`) | Subtitle: `71,518 Unique Patients` |
| `p2_kpi_2` | Card | `(402, 112, 358, 128)` | `[Eligible Index Admissions]` (`97,215`) | Excludes `4,551` Expired/Hospice/Transfer |
| `p2_kpi_3` | Card | `(780, 112, 358, 128)` | `[30-Day Readmission Rate %]` (`11.29%`) | Subtitle: `10,972 Eligible <30d` |
| `p2_kpi_4` | Multi-Row Card | `(1158, 112, 358, 128)` | `[ALOS (Days)]` (`4.40 d`) & `[GMLOS (Days)]` (`3.47 d`) | Shows LOS skew (`GMLOS < ALOS`) |
| `p2_kpi_5` | Card | `(1536, 112, 360, 128)` | `[In-Hospital Mortality Rate %]` (`1.62%`) | Excluded from readmission denominator |
| `p2_a1c_bar` | Clustered Bar Chart | `(24, 260, 926, 368)` | Y: `Dim_A1C_Stage[A1C_Stage_Label]`; X: `[30-Day Readmission Rate %]` | **`Sort by Column = Sort_Order` (`1..4`)**; **X-Axis Min = `0%`** |
| `p2_glu_bar` | Clustered Bar Chart | `(24, 648, 453, 388)` | Y: `Dim_Glucose_Stage[Glucose_Stage_Label]`; X: `[30-Day Readmission Rate %]` | **`Sort by Column = Sort_Order` (`1..4`)**; **X-Axis Min = `0%`** |
| `p2_age_bar` | Clustered Bar Chart | `(497, 648, 453, 388)` | Y: `Dim_Age_Bracket[Age_Bracket]`; X: `[30-Day Readmission Rate %]` | **`Sort by Column = Sort_Order` (`1..10`)**; **X-Axis Min = `0%`** |
| `p2_diag_tbl` | Table | `(970, 260, 926, 776)` | `Dim_Primary_Diagnosis[Primary_Diagnosis_Group]`, `[Eligible Index Admissions]`, `[Eligible 30d Readmissions]`, `[30-Day Readmission Rate %]`, `[ALOS (Days)]` | Right-click Drill-Through source → Page 3 |

---

## 4. Page 3 — `Patient Cohort Drill-Through` (`Fact_Hospital_Encounters`)
**Audience:** Care Coordinators / Nurses · **Page Type:** Drill-Through (`Keep all filters = On`)

- **Drill-Through Fields:** `Dim_Primary_Diagnosis[Primary_Diagnosis_Group]`, `Dim_Age_Bracket[Age_Bracket]`, `Dim_A1C_Stage[A1C_Stage_Label]`
- **Back Navigation:** Top-left Power BI Back Button `(24, 24, 140, 44)` returning to Page 2.

| Visual ID | Type | Position `(x, y, w, h)` | Exact Field Wells & Measures |
|---|---|---|---|
| `p3_kpis` | 4 Cards Row | `(24, 112, 1872, 120)` | `[Eligible Index Admissions]`, `[30-Day Readmission Rate %]`, `[ALOS (Days)]`, `[GMLOS (Days)]` |
| `p3_enc_tbl` | Table | `(24, 252, 1872, 784)` | `Encounter_ID`, `Patient_Nbr`, `Dim_Age_Bracket[Age_Bracket]`, `Dim_Primary_Diagnosis[Primary_Diagnosis_Group]`, `Primary_ICD9_Raw`, `Dim_A1C_Stage[A1C_Stage_Label]`, `Dim_Glucose_Stage[Glucose_Stage_Label]`, `Time_In_Hospital`, `Num_Medications`, `Dim_Discharge_Disposition[Discharge_Disposition_Desc]`, `Is_Readmitted_30d_Eligible` |
