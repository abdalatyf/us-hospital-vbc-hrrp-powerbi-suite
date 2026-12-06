# Report Spec — `Hospital_VBC_Readmissions_360`

## Report identity
- **Report name:** `Hospital_VBC_Readmissions_360`
- **Semantic model:** `Hospital_VBC_Readmissions_360.SemanticModel` (TMDL v3, compatibility level `1702`)
- **Audience:** Hospital C-Suite (CEO/CFO), Chief Medical Officer (CMO), Quality & Care Management Nurses
- **Primary purpose:** Track national CMS FY 2026 HRRP Medicare readmission penalties (`3,055` US hospitals, `18,330` facility-condition pairs) alongside encounter-level clinical quality & readmission drivers (`101,766` UCI 130-US Hospitals inpatient stays)
- **Delivery target:** Local PBIP (`d:\Studying\Tech\Medical AI Lead\Track_02_Milestones\Topic_2_3\project\powerbi\`)

## Semantic model binding
- **Entry mode:** `Local Model`
- **Model name:** `Hospital_VBC_Readmissions_360`
- **connectionString:** `byPath: ../Hospital_VBC_Readmissions_360.SemanticModel`

## User decisions and constraints
- **Scope:** 3-page `1920 × 1080` FHD studio report across 2 decoupled Star Schemas (`Fact_CMS_HRRP` and `Fact_Hospital_Encounters`)
- **Page count:** `3` pages (`Executive CMS HRRP Scorecard`, `Clinical Quality & Readmissions`, `Patient Cohort Drill-Through`)
- **Interactivity:** Top-right dropdown slicers per star, within-star cross-filtering only, Page 2 → Page 3 Drill-Through (`Keep all filters = On` / `acceptsFilterContext: All`) with required Back `actionButton`
- **Design direction:** Clinical Executive Editorial (light `#F8FAFC` canvas, `#FFFFFF` cards, colorblind-safe Okabe-Ito Medicare ERR bands)
- **Publishing:** Local PBIP only (no Fabric upload in this task)
- **Tooling:** `semantic-model-authoring` (Tier 2 TMDL) + `powerbi-report-cli` (`powerbi-report-author 0.5.0` scaffold + validate + preview)
- **Accessibility:** WCAG AA contrast, alt text on all visuals, zero-baseline bar charts (`0%`)
- **Data caveats:** Decoupled eras (`2021–2024` CMS vs. `1999–2008` UCI); CMS `<11` readmission small-cell MNAR suppression (`[CMS Median ERR]` primary across all `11,720` scored pairs; `[CMS Uncensored Discharge-Weighted ERR]` tooltip-only); CMS denominator exclusions (`Expired`, `Hospice`, `Short-Term Transfer`)

## Canonical design contract

```yaml
Design Brief:
  generated_by: powerbi-report-cli
  contract_version: 1
  mode: greenfield
  design_identity:
    tone: "Clinical Executive Editorial"
    signature: "Colorblind-safe Medicare ERR semantic bands (<=1.0000 Blue #1B6CA8, 1.0001-1.1000 Amber #D97706, >1.1000 Vermilion #D95F02)"
  archetype: Executive Summary
  navigation_model: buttons
  color_map:
    - measure: Fact_CMS_HRRP[CMS Penalized Pair Rate %]
      color: "#1B6CA8"
      tint: "#EFF6FF"
    - measure: Fact_CMS_HRRP[CMS Median ERR]
      color: "#D97706"
      tint: "#FFFBEB"
    - measure: Fact_Hospital_Encounters[30-Day Readmission Rate %]
      color: "#D95F02"
      tint: "#FFF7ED"
    - measure: Fact_Hospital_Encounters[GMLOS (Days)]
      color: "#0F766E"
      tint: "#F0FDFA"
  pages:
    - name: Executive CMS HRRP Scorecard
      role: landing
      archetype: Executive
      layout_variant: A
      variant_rationale: "6-condition penalty comparison paired with 51-state ranking pivot separates national condition exposure from geographic variance."
      navigation: []
      page_background: "#F8FAFC"
      layout_summary: "Header + top-right Condition slicer, 5-KPI multi-value cardVisual strip, 7-col Condition benchmark bar chart, 5-col State penalty pivotTable."
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 24, gutter: 20, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:     [1, 1, 9, 2]
            filters:    [9, 1, 13, 2]
            kpis:       [1, 2, 13, 4]
            conditions: [1, 4, 8, 13]
            states:     [8, 4, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "CMS FY 2026 HRRP: 48.15% of Scored US Hospital Pairs Face Penalties"
            purpose: "State the headline national HRRP penalty rate before any chart."
          - id: condition_slicer
            region: filters
            kind: slicer
            field_bindings: Dim_CMS_Condition[Condition_Short_Name]
            slicer_type: dropdown
            slot: 1
            of: 1
          - id: kpi_strip
            region: kpis
            kind: cardVisual
            purpose: "Composite 5-KPI executive scorecard (Hospitals, Scored Pairs, Penalized Pairs, Penalized Rate %, Median ERR)"
            field_bindings:
              - Fact_CMS_HRRP[CMS Total Hospitals]
              - Fact_CMS_HRRP[CMS Scored Pairs]
              - Fact_CMS_HRRP[CMS Penalized Pairs (ERR > 1.0)]
              - Fact_CMS_HRRP[CMS Penalized Pair Rate %]
              - Fact_CMS_HRRP[CMS Median ERR]
            color_strategy: measure_match
            slot: 1
            of: 1
          - id: condition_bar
            region: conditions
            kind: clusteredBarChart
            purpose: "Which of the 6 CMS conditions carry the highest penalty rate?"
            field_bindings:
              Category: Dim_CMS_Condition[Condition_Short_Name]
              Y: Fact_CMS_HRRP[CMS Penalized Pair Rate %]
              Tooltips:
                - Fact_CMS_HRRP[CMS Median ERR]
                - Fact_CMS_HRRP[CMS Scored Hospital Coverage %]
                - Fact_CMS_HRRP[CMS Uncensored Discharge-Weighted ERR]
            sort_policy: value_desc
            color_strategy: measure_match
          - id: state_table
            region: states
            kind: pivotTable
            purpose: "Which US states have the highest HRRP penalty exposure?"
            field_bindings:
              Rows: Dim_Facility[State]
              Values:
                - Fact_CMS_HRRP[CMS Total Hospitals]
                - Fact_CMS_HRRP[CMS Scored Pairs]
                - Fact_CMS_HRRP[CMS Penalized Pair Rate %]
                - Fact_CMS_HRRP[CMS Median ERR]
            color_strategy: semantic
        space_audit:
          content_cell_count: 144
          placed_cell_count: 144
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: conditions, pct_of_content: 44 }
          balance_rationale: "7-col zero-baseline condition chart dominates left while 5-col state exposure pivot balances right; zero dead bands."

    - name: Clinical Quality & Readmissions
      role: detail
      archetype: Analytical
      layout_variant: B
      variant_rationale: "Decoupled UCI encounter star separates ordered biomarker staging (A1C, Glucose, Age) on the left from Diagnosis drill-through drivers on the right."
      navigation: []
      page_background: "#F8FAFC"
      layout_summary: "Header + Exclusion slicer, 5-KPI clinical cardVisual strip, 3 ordered staging bars left, Primary Diagnosis drill-through pivotTable right."
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 24, gutter: 20, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:   [1, 1, 9, 2]
            filters:  [9, 1, 13, 2]
            kpis:     [1, 2, 13, 4]
            a1c:      [1, 4, 7, 8]
            glucose:  [1, 8, 4, 13]
            age:      [4, 8, 7, 13]
            diag_tbl: [7, 4, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "UCI 130-US Hospitals: Eligible 30-Day Readmission Rate Is 11.29% (ALOS 4.40d vs GMLOS 3.47d)"
            purpose: "State the clinical quality & LOS skew finding."
          - id: excl_slicer
            region: filters
            kind: slicer
            field_bindings: Dim_Discharge_Disposition[Exclusion_Category]
            slicer_type: dropdown
            slot: 1
            of: 1
          - id: kpi_strip
            region: kpis
            kind: cardVisual
            purpose: "Composite 5-KPI clinical strip (Total Stays, Eligible Stays, 30d Readmit %, ALOS, GMLOS)"
            field_bindings:
              - Fact_Hospital_Encounters[Total Inpatient Encounters]
              - Fact_Hospital_Encounters[Eligible Index Admissions]
              - Fact_Hospital_Encounters[30-Day Readmission Rate %]
              - Fact_Hospital_Encounters[ALOS (Days)]
              - Fact_Hospital_Encounters[GMLOS (Days)]
            color_strategy: measure_match
            slot: 1
            of: 1
          - id: a1c_bar
            region: a1c
            kind: clusteredBarChart
            purpose: "How does 30-day readmission vary across ordered HbA1c stages?"
            field_bindings:
              Category: Dim_A1C_Stage[A1C_Stage_Label]
              Y: Fact_Hospital_Encounters[30-Day Readmission Rate %]
            sort_policy: sort_by_column
            color_strategy: measure_match
          - id: glucose_bar
            region: glucose
            kind: clusteredBarChart
            purpose: "How does 30-day readmission vary across ordered Glucose stages?"
            field_bindings:
              Category: Dim_Glucose_Stage[Glucose_Stage_Label]
              Y: Fact_Hospital_Encounters[30-Day Readmission Rate %]
            sort_policy: sort_by_column
            color_strategy: unique
          - id: age_bar
            region: age
            kind: clusteredBarChart
            purpose: "How does 30-day readmission vary across ordered Age brackets?"
            field_bindings:
              Category: Dim_Age_Bracket[Age_Bracket]
              Y: Fact_Hospital_Encounters[30-Day Readmission Rate %]
            sort_policy: sort_by_column
            color_strategy: unique
          - id: diag_table
            region: diag_tbl
            kind: pivotTable
            purpose: "Which primary diagnosis groups drive readmissions (right-click to drill through)?"
            field_bindings:
              Rows: Dim_Primary_Diagnosis[Primary_Diagnosis_Group]
              Values:
                - Fact_Hospital_Encounters[Eligible Index Admissions]
                - Fact_Hospital_Encounters[Eligible 30d Readmissions]
                - Fact_Hospital_Encounters[30-Day Readmission Rate %]
                - Fact_Hospital_Encounters[ALOS (Days)]
                - Fact_Hospital_Encounters[GMLOS (Days)]
            color_strategy: semantic
        space_audit:
          content_cell_count: 144
          placed_cell_count: 144
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: diag_tbl, pct_of_content: 38 }
          balance_rationale: "Ordered biomarker staging charts fill left 6 cols while Primary Diagnosis drill-through pivot anchors right 6 cols."

    - name: Patient Cohort Drill-Through
      role: drillthrough
      archetype: Operational
      layout_variant: A
      variant_rationale: "Care Management nurses need inherited cohort KPIs on top and a full-width actionable encounter queue below."
      navigation:
        - element: button
          action: Back
          label: "Back to Clinical Quality"
      page_background: "#F8FAFC"
      layout_summary: "Header + Back button, 4-KPI cohort cardVisual strip, full-width encounter tableEx."
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 24, gutter: 20, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:  [1, 1, 10, 2]
            filters: [10, 1, 13, 2]
            kpis:    [1, 2, 13, 4]
            detail:  [1, 4, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "Patient Cohort Drill-Through — 72-Hour Post-Discharge Outreach Queue"
            purpose: "Operational care-coordinator handoff header."
          - id: back_btn
            region: filters
            kind: actionButton
            purpose: "Return to Clinical Quality page"
            slot: 1
            of: 1
          - id: p3_kpi_strip
            region: kpis
            kind: cardVisual
            purpose: "Composite 4-KPI inherited cohort summary"
            field_bindings:
              - Fact_Hospital_Encounters[Eligible Index Admissions]
              - Fact_Hospital_Encounters[30-Day Readmission Rate %]
              - Fact_Hospital_Encounters[ALOS (Days)]
              - Fact_Hospital_Encounters[GMLOS (Days)]
            color_strategy: measure_match
            slot: 1
            of: 1
          - id: encounter_table
            region: detail
            kind: tableEx
            purpose: "Actionable patient encounter queue for 72-hour follow-up"
            field_bindings:
              - Fact_Hospital_Encounters[Encounter_ID]
              - Fact_Hospital_Encounters[Patient_Nbr]
              - Dim_Age_Bracket[Age_Bracket]
              - Dim_Primary_Diagnosis[Primary_Diagnosis_Group]
              - Fact_Hospital_Encounters[Primary_ICD9_Raw]
              - Dim_A1C_Stage[A1C_Stage_Label]
              - Fact_Hospital_Encounters[Time_In_Hospital]
              - Fact_Hospital_Encounters[Num_Medications]
              - Dim_Discharge_Disposition[Discharge_Disposition_Desc]
              - Fact_Hospital_Encounters[Is_Readmitted_30d_Eligible]
            color_strategy: none
        space_audit:
          content_cell_count: 144
          placed_cell_count: 144
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: detail, pct_of_content: 75 }
          balance_rationale: "Operational outreach table claims 75% of canvas beneath the 4-KPI cohort strip."
  interaction_pattern:
    drill_targets: ["Patient Cohort Drill-Through (Primary_Diagnosis_Group, Age_Bracket, A1C_Stage_Label)"]
    cross_filter_rules: "Within-star Filter only; zero cross-filtering between Fact_CMS_HRRP and Fact_Hospital_Encounters."
  accessibility:
    alt_text_strategy: "headline+trend on every chart and table"
    contrast_notes: "WCAG AA contrast >= 4.5:1 on #FFFFFF/#F8FAFC; Okabe-Ito Blue/Amber/Vermilion bands."
  theme:
    base: "references/design/assets/base.json adapted with ClinicalExecutive-2026a1b2.json"
    user_overrides: "Preserve zero-baseline bars and <=1.0000 / 1.0001-1.1000 / >1.1000 Medicare penalty colors."
```
