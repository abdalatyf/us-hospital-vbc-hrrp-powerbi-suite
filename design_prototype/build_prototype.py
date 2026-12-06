"""
build_prototype.py — Stage 1 Visual Design Prototype Generator
Hospital_VBC_Readmissions_360 (1920 x 1080 Studio Canvas)

Reads 100% real public US hospital data from ../star_schema/hospital_vbc_star.sqlite3
and generates a self-contained, interactive HTML + Tailwind CSS 3-page dashboard
prototype (Hospital_VBC_Readmissions_360_Prototype.html).
"""
from __future__ import annotations

import json
import math
import sqlite3
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
DB_PATH = PROJECT_DIR / "star_schema" / "hospital_vbc_star.sqlite3"
OUT_HTML = HERE / "Hospital_VBC_Readmissions_360_Prototype.html"


def _weighted_err(rows: list[tuple[int | None, float | None, float | None]]) -> float | None:
    num = 0.0
    den = 0.0
    for dis, pred, exp in rows:
        if dis is not None and pred is not None and exp is not None:
            num += dis * pred
            den += dis * exp
    return round(num / den, 4) if den > 0 else None


def query_dashboard_data(db_path: Path) -> dict:
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite warehouse not found at {db_path}")

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = conn.cursor()

    # -------------------------------------------------------------------------
    # PAGE 1: CMS FY 2026 HRRP
    # -------------------------------------------------------------------------
    cms_all_rows = cur.execute("""
        SELECT
            f.Facility_ID,
            d.State,
            c.Condition_Short_Name,
            c.Clinical_Domain,
            f.Number_of_Discharges,
            f.Excess_Readmission_Ratio,
            f.Predicted_Readmission_Rate,
            f.Expected_Readmission_Rate,
            f.Is_Scored_ERR,
            f.Is_Penalized_ERR
        FROM Fact_CMS_HRRP f
        JOIN Dim_Facility d ON d.Facility_ID = f.Facility_ID
        JOIN Dim_CMS_Condition c ON c.Measure_Name = f.Measure_Name
    """).fetchall()

    total_hospitals = len({r[0] for r in cms_all_rows})
    total_jurisdictions = len({r[1] for r in cms_all_rows})
    scored_errs = [r[5] for r in cms_all_rows if r[8] == 1 and r[5] is not None]
    penalized_count = sum(r[9] for r in cms_all_rows)
    cms_overall = {
        "total_hospitals": total_hospitals,
        "total_jurisdictions": total_jurisdictions,
        "total_pairs": len(cms_all_rows),
        "scored_pairs": len(scored_errs),
        "suppressed_pairs": len(cms_all_rows) - len(scored_errs),
        "penalized_pairs": penalized_count,
        "penalized_rate_pct": round(100.0 * penalized_count / len(scored_errs), 2),
        "median_err": round(statistics.median(scored_errs), 4),
        "weighted_err": _weighted_err([(r[4], r[6], r[7]) for r in cms_all_rows]),
    }

    # Condition breakdown
    cond_groups: dict[str, list] = {}
    for r in cms_all_rows:
        cond_groups.setdefault(r[2], []).append(r)

    cms_conditions = []
    for cond, rows in cond_groups.items():
        errs = [r[5] for r in rows if r[8] == 1 and r[5] is not None]
        pen = sum(r[9] for r in rows)
        cms_conditions.append({
            "condition": cond,
            "domain": rows[0][3],
            "total_pairs": len(rows),
            "scored_pairs": len(errs),
            "scored_coverage_pct": round(100.0 * len(errs) / total_hospitals, 1),
            "penalized_pairs": pen,
            "penalized_rate_pct": round(100.0 * pen / len(errs), 2) if errs else 0.0,
            "median_err": round(statistics.median(errs), 4) if errs else None,
            "weighted_err": _weighted_err([(r[4], r[6], r[7]) for r in rows]),
        })
    cms_conditions.sort(key=lambda x: x["penalized_rate_pct"], reverse=True)

    # State x Condition summary for live Page 1 filtering
    state_cond_map: dict[tuple[str, str], list] = {}
    state_all_map: dict[str, list] = {}
    for r in cms_all_rows:
        state_cond_map.setdefault((r[1], r[2]), []).append(r)
        state_all_map.setdefault(r[1], []).append(r)

    def _summarize_state(state: str, rows: list) -> dict:
        errs = [r[5] for r in rows if r[8] == 1 and r[5] is not None]
        pen = sum(r[9] for r in rows)
        hospitals = len({r[0] for r in rows})
        return {
            "state": state,
            "hospitals": hospitals,
            "scored_pairs": len(errs),
            "penalized_pairs": pen,
            "penalized_rate_pct": round(100.0 * pen / len(errs), 1) if errs else 0.0,
            "median_err": round(statistics.median(errs), 4) if errs else None,
            "weighted_err": _weighted_err([(r[4], r[6], r[7]) for r in rows]),
        }

    cms_states_by_condition: dict[str, list[dict]] = {
        "All": [_summarize_state(st, rows) for st, rows in state_all_map.items()]
    }
    for cond in cond_groups:
        st_rows = [
            _summarize_state(st, rows)
            for (st, c_name), rows in state_cond_map.items()
            if c_name == cond
        ]
        cms_states_by_condition[cond] = st_rows

    # -------------------------------------------------------------------------
    # PAGE 2: UCI 130-US HOSPITALS CLINICAL QUALITY
    # -------------------------------------------------------------------------
    los_vals = [
        r[0]
        for r in cur.execute(
            "SELECT Time_In_Hospital FROM Fact_Hospital_Encounters WHERE Time_In_Hospital > 0"
        ).fetchall()
    ]
    alos = round(sum(los_vals) / len(los_vals), 2)
    gmlos = round(math.exp(sum(math.log(x) for x in los_vals) / len(los_vals)), 2)

    tot_enc, uniq_pts, elig_idx, elig_r30, raw_r30, expired_cnt, first_elig, first_r30 = cur.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT Patient_Nbr),
            SUM(Is_Eligible_Index),
            SUM(Is_Readmitted_30d_Eligible),
            SUM(Is_Readmitted_30d_Raw),
            SUM(Is_Expired),
            SUM(CASE WHEN Is_First_Patient_Encounter = 1 AND Is_Eligible_Index = 1 THEN 1 ELSE 0 END),
            SUM(CASE WHEN Is_First_Patient_Encounter = 1 AND Is_Readmitted_30d_Eligible = 1 THEN 1 ELSE 0 END)
        FROM Fact_Hospital_Encounters
    """).fetchone()

    uci_overall = {
        "total_encounters": tot_enc,
        "unique_patients": uniq_pts,
        "eligible_index": elig_idx,
        "excluded_stays": tot_enc - elig_idx,
        "eligible_r30": elig_r30,
        "eligible_r30_pct": round(100.0 * elig_r30 / elig_idx, 2),
        "raw_r30_pct": round(100.0 * raw_r30 / tot_enc, 2),
        "first_enc_r30_pct": round(100.0 * first_r30 / first_elig, 2),
        "mortality_pct": round(100.0 * expired_cnt / tot_enc, 2),
        "alos_days": alos,
        "gmlos_days": gmlos,
    }

    a1c_stages = [
        {
            "sort_order": r[0],
            "label": r[1],
            "total": r[2],
            "eligible": r[3],
            "r30_count": r[4],
            "r30_pct": r[5],
            "alos": r[6],
        }
        for r in cur.execute("""
            SELECT Sort_Order, A1C_Stage_Label, Total_Encounters,
                   Eligible_Index_Encounters, Eligible_30d_Readmissions,
                   Readmission_Rate_Pct, ALOS_Days
            FROM vw_uci_a1c_readmission
            ORDER BY Sort_Order
        """).fetchall()
    ]

    glucose_stages = [
        {
            "sort_order": r[0],
            "label": r[1],
            "eligible": r[2],
            "r30_count": r[3],
            "r30_pct": r[4],
        }
        for r in cur.execute("""
            SELECT
                g.Sort_Order,
                g.Glucose_Stage_Label,
                SUM(f.Is_Eligible_Index),
                SUM(f.Is_Readmitted_30d_Eligible),
                ROUND(100.0 * SUM(f.Is_Readmitted_30d_Eligible) / NULLIF(SUM(f.Is_Eligible_Index), 0), 2)
            FROM Fact_Hospital_Encounters f
            JOIN Dim_Glucose_Stage g ON g.Glucose_Stage_Key = f.Glucose_Stage_Key
            GROUP BY g.Sort_Order, g.Glucose_Stage_Label
            ORDER BY g.Sort_Order
        """).fetchall()
    ]

    age_brackets = [
        {
            "sort_order": r[0],
            "label": r[1],
            "eligible": r[2],
            "r30_count": r[3],
            "r30_pct": r[4],
        }
        for r in cur.execute("""
            SELECT
                ag.Sort_Order,
                ag.Age_Bracket,
                SUM(f.Is_Eligible_Index),
                SUM(f.Is_Readmitted_30d_Eligible),
                ROUND(100.0 * SUM(f.Is_Readmitted_30d_Eligible) / NULLIF(SUM(f.Is_Eligible_Index), 0), 2)
            FROM Fact_Hospital_Encounters f
            JOIN Dim_Age_Bracket ag ON ag.Age_Bracket_Key = f.Age_Bracket_Key
            GROUP BY ag.Sort_Order, ag.Age_Bracket
            ORDER BY ag.Sort_Order
        """).fetchall()
    ]

    diagnosis_drivers = []
    for r in cur.execute("""
        SELECT
            d.Primary_Diagnosis_Group,
            COUNT(*) AS total_enc,
            SUM(f.Is_Eligible_Index) AS elig_enc,
            SUM(f.Is_Readmitted_30d_Eligible) AS r30_cnt,
            ROUND(100.0 * SUM(f.Is_Readmitted_30d_Eligible) / NULLIF(SUM(f.Is_Eligible_Index), 0), 2) AS r30_pct,
            ROUND(AVG(f.Time_In_Hospital), 2) AS alos
        FROM Fact_Hospital_Encounters f
        JOIN Dim_Primary_Diagnosis d ON d.Primary_Diag_Key = f.Primary_Diag_Key
        GROUP BY d.Primary_Diagnosis_Group
        ORDER BY r30_pct DESC
    """).fetchall():
        diagnosis_drivers.append({
            "diagnosis_group": r[0],
            "total": r[1],
            "eligible": r[2],
            "r30_count": r[3],
            "r30_pct": r[4],
            "alos": r[5],
        })

    # -------------------------------------------------------------------------
    # PAGE 3: COHORT ROLLUPS (Diagnosis x A1C) + REAL ENCOUNTER SAMPLE
    # -------------------------------------------------------------------------
    cohort_buckets: dict[str, dict] = {}
    for diag_grp, a1c_lbl, is_elig, is_r30, los_d in cur.execute("""
        SELECT
            d.Primary_Diagnosis_Group,
            a1c.A1C_Stage_Label,
            f.Is_Eligible_Index,
            f.Is_Readmitted_30d_Eligible,
            f.Time_In_Hospital
        FROM Fact_Hospital_Encounters f
        JOIN Dim_Primary_Diagnosis d ON d.Primary_Diag_Key = f.Primary_Diag_Key
        JOIN Dim_A1C_Stage a1c ON a1c.A1C_Stage_Key = f.A1C_Stage_Key
    """).fetchall():
        for key in (
            "All||All",
            f"{diag_grp}||All",
            f"All||{a1c_lbl}",
            f"{diag_grp}||{a1c_lbl}",
        ):
            b = cohort_buckets.setdefault(
                key, {"elig": 0, "r30": 0, "los_sum": 0, "ln_sum": 0.0, "los_cnt": 0}
            )
            b["elig"] += is_elig
            b["r30"] += is_r30
            if los_d > 0:
                b["los_sum"] += los_d
                b["ln_sum"] += math.log(los_d)
                b["los_cnt"] += 1

    cohort_stats = {}
    for key, b in cohort_buckets.items():
        cohort_stats[key] = {
            "eligible": b["elig"],
            "r30_count": b["r30"],
            "r30_pct": round(100.0 * b["r30"] / b["elig"], 2) if b["elig"] else 0.0,
            "alos": round(b["los_sum"] / b["los_cnt"], 2) if b["los_cnt"] else 0.0,
            "gmlos": round(math.exp(b["ln_sum"] / b["los_cnt"]), 2) if b["los_cnt"] else 0.0,
        }

    # Stratified real sample (up to 4 encounters per Diagnosis x A1C cell, prioritizing <30d)
    encounters_sample = []
    for drv in diagnosis_drivers:
        grp = drv["diagnosis_group"]
        for a1c_row in a1c_stages:
            a1c_lbl = a1c_row["label"]
            rows = cur.execute("""
                SELECT
                    f.Encounter_ID,
                    f.Patient_Nbr,
                    ag.Age_Bracket,
                    d.Primary_Diagnosis_Group,
                    f.Primary_ICD9_Raw,
                    a1c.A1C_Stage_Label,
                    glu.Glucose_Stage_Label,
                    f.Time_In_Hospital,
                    f.Num_Medications,
                    dd.Discharge_Disposition_Desc,
                    f.Is_Readmitted_30d_Eligible
                FROM Fact_Hospital_Encounters f
                JOIN Dim_Primary_Diagnosis d ON d.Primary_Diag_Key = f.Primary_Diag_Key
                JOIN Dim_Age_Bracket ag ON ag.Age_Bracket_Key = f.Age_Bracket_Key
                JOIN Dim_A1C_Stage a1c ON a1c.A1C_Stage_Key = f.A1C_Stage_Key
                JOIN Dim_Glucose_Stage glu ON glu.Glucose_Stage_Key = f.Glucose_Stage_Key
                JOIN Dim_Discharge_Disposition dd ON dd.Discharge_Disposition_ID = f.Discharge_Disposition_ID
                WHERE f.Is_Eligible_Index = 1
                  AND d.Primary_Diagnosis_Group = ?
                  AND a1c.A1C_Stage_Label = ?
                ORDER BY f.Is_Readmitted_30d_Eligible DESC, f.Time_In_Hospital DESC, f.Encounter_ID ASC
                LIMIT 4
            """, (grp, a1c_lbl)).fetchall()
            for row in rows:
                encounters_sample.append({
                    "encounter_id": row[0],
                    "patient_nbr": row[1],
                    "age_bracket": row[2],
                    "diagnosis_group": row[3],
                    "icd9": row[4],
                    "a1c_stage": row[5],
                    "glucose_stage": row[6],
                    "los_days": row[7],
                    "num_meds": row[8],
                    "disposition": row[9],
                    "readmitted_30d": row[10],
                })

    conn.close()
    return {
        "cms_overall": cms_overall,
        "cms_conditions": cms_conditions,
        "cms_states_by_condition": cms_states_by_condition,
        "uci_overall": uci_overall,
        "a1c_stages": a1c_stages,
        "glucose_stages": glucose_stages,
        "age_brackets": age_brackets,
        "diagnosis_drivers": diagnosis_drivers,
        "cohort_stats": cohort_stats,
        "encounters_sample": encounters_sample,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hospital_VBC_Readmissions_360 — 1920x1080 Design Prototype</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { background: #E2E8F0; font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif; color: #0F172A; }
    .canvas-1080 { width: 1920px; min-height: 1080px; background: #F8FAFC; }
    @media (max-width: 1960px) {
      .canvas-wrapper { overflow-x: auto; }
    }
    .pbi-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }
    .tab-active { background: #0F172A; color: #FFFFFF; border-color: #0F172A; }
    .tab-idle { background: #FFFFFF; color: #334155; border-color: #CBD5E1; }
    .pill-active { background: #1B6CA8; color: #FFFFFF; border-color: #1B6CA8; }
    .pill-idle { background: #F8FAFC; color: #334155; border-color: #CBD5E1; }
  </style>
</head>
<body class="p-4">
  <div class="canvas-wrapper">
    <div id="app" class="canvas-1080 mx-auto border border-slate-300 rounded-xl overflow-hidden flex flex-col justify-between">
      <!-- TOP EXECUTIVE HEADER & PAGE SWITCHER -->
      <header class="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between">
        <div class="flex items-center gap-4">
          <div class="w-10 h-10 rounded-lg flex items-center justify-center text-white font-bold text-lg" style="background:#1B6CA8;">H+</div>
          <div>
            <div class="flex items-center gap-3">
              <h1 class="text-xl font-bold tracking-tight text-slate-900">Hospital VBC &amp; CMS HRRP Readmissions 360</h1>
              <span class="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-slate-100 text-slate-700 border border-slate-200">1920 × 1080 Studio Prototype</span>
            </div>
            <p class="text-xs text-slate-500 mt-0.5">Two Decoupled Kimball Star Schemas · CMS FY 2026 HRRP (N = 18,330 Pairs / 3,055 Hospitals) + UCI 130-US Hospitals (N = 101,766 Stays)</p>
          </div>
        </div>

        <nav class="flex items-center gap-2" aria-label="Report Pages">
          <button onclick="switchPage(1)" id="tab-1" class="px-4 py-2 rounded-lg text-sm font-semibold border transition tab-active">
            1. Executive CMS HRRP Scorecard
          </button>
          <button onclick="switchPage(2)" id="tab-2" class="px-4 py-2 rounded-lg text-sm font-semibold border transition tab-idle">
            2. Clinical Quality &amp; Readmissions
          </button>
          <button onclick="switchPage(3)" id="tab-3" class="px-4 py-2 rounded-lg text-sm font-semibold border transition tab-idle">
            3. Patient Cohort Drill-Through
          </button>
        </nav>
      </header>

      <!-- MAIN CANVAS AREA -->
      <main class="flex-1 p-6">
        <!-- ===================== PAGE 1: CMS HRRP ===================== -->
        <section id="page-1" class="space-y-5">
          <!-- Condition Slicer Strip -->
          <div class="pbi-card px-5 py-3 flex items-center justify-between">
            <div class="flex items-center gap-3 flex-wrap">
              <span class="text-xs font-bold uppercase tracking-wider text-slate-500">CMS HRRP Condition Slicer:</span>
              <div id="p1-condition-pills" class="flex items-center gap-2 flex-wrap"></div>
            </div>
            <div class="flex items-center gap-4 text-xs text-slate-600">
              <span><span class="inline-block w-3 h-3 rounded-sm mr-1 align-middle" style="background:#1B6CA8;"></span>Unpenalized (&le; 1.0000)</span>
              <span><span class="inline-block w-3 h-3 rounded-sm mr-1 align-middle" style="background:#D97706;"></span>Moderate Penalty (1.0001–1.1000)</span>
              <span><span class="inline-block w-3 h-3 rounded-sm mr-1 align-middle" style="background:#D95F02;"></span>Severe Penalty (&gt; 1.1000)</span>
            </div>
          </div>

          <!-- KPI Row (5 Cards) -->
          <div class="grid grid-cols-5 gap-5" id="p1-kpis"></div>

          <!-- Main Visuals Row -->
          <div class="grid grid-cols-12 gap-5">
            <!-- Left 7 cols: 6-Condition Benchmark Zero-Baseline Chart -->
            <div class="col-span-7 pbi-card p-6 flex flex-col justify-between">
              <div>
                <div class="flex items-start justify-between mb-4">
                  <div>
                    <h2 class="text-base font-bold text-slate-900">CMS Penalized Pair Rate % &amp; Median ERR by Condition</h2>
                    <p class="text-xs text-slate-500 mt-0.5">Zero-baseline horizontal bar chart (0% to 100%, dashed 50% threshold) · Hover ERR badge for uncensored discharge-weighted tooltip</p>
                  </div>
                  <span class="px-2.5 py-1 text-xs font-semibold rounded bg-slate-100 text-slate-700">FY 2026 · 07/2021–06/2024</span>
                </div>
                <div id="p1-condition-bars" class="space-y-4 mt-4"></div>
              </div>
              <div class="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span>Suppressed CMS pairs ('Not Available' / 'Too Few to Report') stored as NULL/BLANK — never coerced to 0.</span>
                <span class="font-semibold text-slate-700">Star Schema 1: Fact_CMS_HRRP</span>
              </div>
            </div>

            <!-- Right 5 cols: Top & Bottom States Table -->
            <div class="col-span-5 pbi-card p-6 flex flex-col justify-between">
              <div>
                <div class="flex items-start justify-between mb-3">
                  <div>
                    <h2 class="text-base font-bold text-slate-900" id="p1-state-title">US Jurisdictions Ranked by Penalty Exposure</h2>
                    <p class="text-xs text-slate-500 mt-0.5">Top 8 highest-penalty &amp; lowest-penalty benchmark states (min 15 scored pairs)</p>
                  </div>
                </div>
                <div class="overflow-hidden border border-slate-200 rounded-lg mt-3">
                  <table class="w-full text-left border-collapse text-sm">
                    <thead class="bg-slate-50 text-xs font-semibold text-slate-600 uppercase border-b border-slate-200">
                      <tr>
                        <th class="px-3 py-2.5">State</th>
                        <th class="px-3 py-2.5 text-right">Hospitals</th>
                        <th class="px-3 py-2.5 text-right">Scored</th>
                        <th class="px-3 py-2.5 text-right">Penalized %</th>
                        <th class="px-3 py-2.5 text-right" title="Primary KPI across all 11,720 scored pairs (unbiased by CMS &lt;11 MNAR discharge suppression)">Median ERR</th>
                      </tr>
                    </thead>
                    <tbody id="p1-state-table" class="divide-y divide-slate-100"></tbody>
                  </table>
                </div>
              </div>
              <div class="mt-4 pt-3 border-t border-slate-100 text-xs text-slate-500 flex justify-between">
                <span>Primary ERR = Median across all scored pairs (avoids CMS &lt;11 MNAR drop)</span>
                <span class="font-semibold text-slate-700">51 Jurisdictions</span>
              </div>
            </div>
          </div>
        </section>

        <!-- ===================== PAGE 2: UCI CLINICAL QUALITY ===================== -->
        <section id="page-2" class="hidden space-y-5">
          <!-- Context Banner -->
          <div class="pbi-card px-5 py-3 flex items-center justify-between">
            <div class="flex items-center gap-3">
              <span class="px-2.5 py-1 text-xs font-bold rounded bg-teal-50 text-teal-800 border border-teal-200">Decoupled Star Schema 2</span>
              <span class="text-sm text-slate-700">UCI 130-US Hospitals Inpatient Encounters (1999–2008) · CMS Denominator Exclusions Applied (Expired, Hospice, Short-Term Transfer)</span>
            </div>
            <div class="text-xs font-semibold text-slate-600">
              Click any Primary Diagnosis row on the right to simulate <span style="color:#1B6CA8;">Page 2 → Page 3 Drill-Through</span>
            </div>
          </div>

          <!-- KPI Row (5 Cards) -->
          <div class="grid grid-cols-5 gap-5" id="p2-kpis"></div>

          <!-- Main Visuals Row -->
          <div class="grid grid-cols-12 gap-5">
            <!-- Left 6 cols: Ordered Clinical Staging (A1C + Glucose + Age) -->
            <div class="col-span-6 space-y-5">
              <div class="pbi-card p-5">
                <div class="flex items-center justify-between mb-3">
                  <div>
                    <h2 class="text-base font-bold text-slate-900">30-Day Readmission Rate % by HbA1c Stage <span class="text-xs font-normal text-slate-500">(Sort by Column: 1→4)</span></h2>
                    <p class="text-xs text-slate-500">Zero-baseline chart · Untested inpatient A1C (80,804 stays) carries the highest readmission rate (11.58%)</p>
                  </div>
                </div>
                <div id="p2-a1c-bars" class="space-y-2.5"></div>
              </div>

              <div class="grid grid-cols-2 gap-5">
                <div class="pbi-card p-5">
                  <h3 class="text-sm font-bold text-slate-900 mb-1">Serum Glucose Stage <span class="text-xs font-normal text-slate-500">(1→4)</span></h3>
                  <p class="text-xs text-slate-500 mb-3">Ordered clinical severity</p>
                  <div id="p2-glucose-bars" class="space-y-2"></div>
                </div>

                <div class="pbi-card p-5">
                  <h3 class="text-sm font-bold text-slate-900 mb-1">Age Bracket Trend <span class="text-xs font-normal text-slate-500">(1→10)</span></h3>
                  <p class="text-xs text-slate-500 mb-3">Eligible 30d readmission %</p>
                  <div id="p2-age-bars" class="space-y-1.5"></div>
                </div>
              </div>
            </div>

            <!-- Right 6 cols: Primary Diagnosis Drivers + Drill-Through -->
            <div class="col-span-6 pbi-card p-6 flex flex-col justify-between">
              <div>
                <div class="flex items-start justify-between mb-3">
                  <div>
                    <h2 class="text-base font-bold text-slate-900">Primary Diagnosis Readmission Drivers (ICD-9 Group)</h2>
                    <p class="text-xs text-slate-500 mt-0.5">Principal diagnosis grain (no secondary diagnosis fan-out) · Click a row to drill through to Page 3</p>
                  </div>
                  <span class="px-2.5 py-1 text-xs font-semibold rounded bg-blue-50 text-blue-800 border border-blue-200">Drill-Through Enabled</span>
                </div>
                <div class="overflow-hidden border border-slate-200 rounded-lg mt-2">
                  <table class="w-full text-left border-collapse text-sm">
                    <thead class="bg-slate-50 text-xs font-semibold text-slate-600 uppercase border-b border-slate-200">
                      <tr>
                        <th class="px-3 py-2.5">Primary Diagnosis Group</th>
                        <th class="px-3 py-2.5 text-right">Eligible Stays</th>
                        <th class="px-3 py-2.5 text-right">30d Readmits</th>
                        <th class="px-3 py-2.5 text-right">Readmit %</th>
                        <th class="px-3 py-2.5 text-right">ALOS</th>
                        <th class="px-3 py-2.5 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody id="p2-diag-table" class="divide-y divide-slate-100"></tbody>
                  </table>
                </div>
              </div>
              <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span>Raw denominator (11.16%) understates risk vs. CMS-aligned eligible denominator (11.29%)</span>
                <span class="font-semibold text-slate-700">First-Encounter Sensitivity: 9.01%</span>
              </div>
            </div>
          </div>
        </section>

        <!-- ===================== PAGE 3: DRILL-THROUGH ===================== -->
        <section id="page-3" class="hidden space-y-5">
          <!-- Drill-Through Filter Context Bar -->
          <div class="pbi-card px-5 py-3.5 flex items-center justify-between">
            <div class="flex items-center gap-3 flex-wrap">
              <button onclick="switchPage(2)" class="px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-300 bg-slate-50 hover:bg-slate-100 text-slate-800">
                ← Back to Page 2
              </button>
              <span class="px-2.5 py-1 text-xs font-bold rounded bg-emerald-50 text-emerald-800 border border-emerald-200">Keep all filters = On</span>
              <div class="flex items-center gap-2 text-xs">
                <span class="font-semibold text-slate-500">Inherited Diagnosis Filter:</span>
                <select id="p3-diag-filter" onchange="renderPage3()" class="px-2.5 py-1 border border-slate-300 rounded-md bg-white text-slate-800 font-semibold"></select>
                <span class="font-semibold text-slate-500 ml-2">HbA1c Filter:</span>
                <select id="p3-a1c-filter" onchange="renderPage3()" class="px-2.5 py-1 border border-slate-300 rounded-md bg-white text-slate-800 font-semibold">
                  <option value="All">All A1C Stages</option>
                  <option value="Not Tested">Not Tested</option>
                  <option value="Norm">Norm</option>
                  <option value=">7">&gt;7</option>
                  <option value=">8">&gt;8</option>
                </select>
              </div>
            </div>
            <div class="text-xs text-slate-500">Care Management Post-Discharge Outreach Queue (100% Real De-Identified Encounters)</div>
          </div>

          <!-- Cohort Summary Strip -->
          <div class="grid grid-cols-4 gap-5" id="p3-kpis"></div>

          <!-- Encounter Table -->
          <div class="pbi-card p-6">
            <div class="flex items-center justify-between mb-3">
              <div>
                <h2 class="text-base font-bold text-slate-900">Actionable Patient Encounter Cohort (Eligible Index Discharges)</h2>
                <p class="text-xs text-slate-500">Sorted by 30-day readmission status &amp; LOS to prioritize 72-hour transitional care calls</p>
              </div>
              <span id="p3-row-count" class="text-xs font-semibold text-slate-600"></span>
            </div>
            <div class="overflow-x-auto border border-slate-200 rounded-lg">
              <table class="w-full text-left border-collapse text-sm">
                <thead class="bg-slate-50 text-xs font-semibold text-slate-600 uppercase border-b border-slate-200">
                  <tr>
                    <th class="px-3 py-2.5">Encounter ID</th>
                    <th class="px-3 py-2.5">Patient Nbr</th>
                    <th class="px-3 py-2.5">Age</th>
                    <th class="px-3 py-2.5">Primary Diagnosis (ICD-9)</th>
                    <th class="px-3 py-2.5">HbA1c Stage</th>
                    <th class="px-3 py-2.5">Glucose</th>
                    <th class="px-3 py-2.5 text-right">LOS (d)</th>
                    <th class="px-3 py-2.5 text-right">Meds</th>
                    <th class="px-3 py-2.5">Discharge Disposition</th>
                    <th class="px-3 py-2.5 text-center">30d Readmit</th>
                  </tr>
                </thead>
                <tbody id="p3-table-body" class="divide-y divide-slate-100"></tbody>
              </table>
            </div>
          </div>
        </section>
      </main>

      <!-- FOOTER -->
      <footer class="bg-white border-t border-slate-200 px-6 py-2.5 flex items-center justify-between text-xs text-slate-500">
        <span>Data Sources: CMS Provider Data Catalog (9n3s-kdb3, Public Domain) · UCI Diabetes 130-US Hospitals (Strack et al., BioMed Res Int 2014, CC BY 4.0)</span>
        <span class="font-semibold text-slate-700">100% Real Public US Hospital Data · 0 Synthetic Rows · Zero PHI</span>
      </footer>
    </div>
  </div>

  <script>
    const DATA = __DATA_JSON__;
    let activePage = 1;
    let selectedCondition = "All";
    let selectedDiagFilter = "Diabetes";

    function fmtNum(n) { return n.toLocaleString("en-US"); }

    function errColor(err) {
      if (err === null || err === undefined) return "#64748B";
      if (err <= 1.0000) return "#1B6CA8";
      if (err <= 1.1000) return "#D97706";
      return "#D95F02";
    }

    function errBadge(err, wtdErr) {
      if (err === null || err === undefined) return '<span class="px-2 py-0.5 rounded text-xs bg-slate-100 text-slate-500">N/A</span>';
      const c = errColor(err);
      const bg = err <= 1.0000 ? "#EFF6FF" : err <= 1.1000 ? "#FFFBEB" : "#FFF7ED";
      const tip = (wtdErr !== null && wtdErr !== undefined)
        ? `Uncensored Discharge-Weighted ERR: ${wtdErr.toFixed(4)} (excludes CMS &lt;11 readmission suppressed rows — MNAR bias)`
        : "Uncensored Discharge-Weighted ERR unavailable (all rows CMS &lt;11 suppressed)";
      return `<span title="${tip}" class="px-2 py-0.5 rounded text-xs font-bold cursor-help" style="color:${c}; background:${bg};">${err.toFixed(4)}</span>`;
    }

    function switchPage(p) {
      activePage = p;
      [1, 2, 3].forEach(i => {
        document.getElementById(`page-${i}`).classList.toggle("hidden", i !== p);
        const btn = document.getElementById(`tab-${i}`);
        btn.className = `px-4 py-2 rounded-lg text-sm font-semibold border transition ${i === p ? "tab-active" : "tab-idle"}`;
      });
      if (p === 3) renderPage3();
    }

    function selectCondition(cond) {
      selectedCondition = cond;
      renderPage1();
    }

    function drillToDiagnosis(diag) {
      selectedDiagFilter = diag;
      document.getElementById("p3-diag-filter").value = diag;
      switchPage(3);
    }

    function renderPage1() {
      const conds = ["All", ...DATA.cms_conditions.map(c => c.condition)];
      document.getElementById("p1-condition-pills").innerHTML = conds.map(c => `
        <button onclick="selectCondition('${c}')" class="px-3 py-1 rounded-full text-xs font-semibold border transition ${c === selectedCondition ? "pill-active" : "pill-idle"}">
          ${c}
        </button>
      `).join("");

      let kpiCards;
      if (selectedCondition === "All") {
        kpiCards = [
          { label: "Medicare Hospitals", val: fmtNum(DATA.cms_overall.total_hospitals), sub: "51 US Jurisdictions (50 States + DC)", accent: "#1B6CA8", tip: "" },
          { label: "CMS Scored Pairs", val: fmtNum(DATA.cms_overall.scored_pairs), sub: "Non-null ERR (6,610 suppressed kept NULL)", accent: "#0F766E", tip: "" },
          { label: "Penalized Pairs (ERR > 1.0)", val: fmtNum(DATA.cms_overall.penalized_pairs), sub: "Subject to Medicare DRG reduction", accent: "#D95F02", tip: "" },
          { label: "Penalized Pair Rate %", val: `${DATA.cms_overall.penalized_rate_pct.toFixed(2)}%`, sub: "Penalized / Scored pairs", accent: "#64748B", tip: "" },
          { label: "National Median ERR", val: DATA.cms_overall.median_err.toFixed(4), sub: "All 11,720 scored pairs (hover for wtd ERR)", accent: errColor(DATA.cms_overall.median_err), tip: `Uncensored Discharge-Weighted ERR (n=8,037): ${DATA.cms_overall.weighted_err.toFixed(4)} (excludes 3,683 CMS &lt;11 suppressed pairs)` }
        ];
      } else {
        const c = DATA.cms_conditions.find(x => x.condition === selectedCondition);
        kpiCards = [
          { label: "Scored Hospital Coverage %", val: `${c.scored_coverage_pct.toFixed(1)}%`, sub: `${fmtNum(c.scored_pairs)} of ${fmtNum(DATA.cms_overall.total_hospitals)} US hospitals scored`, accent: "#1B6CA8", tip: "" },
          { label: `${c.condition} Scored Pairs`, val: fmtNum(c.scored_pairs), sub: `${fmtNum(c.total_pairs - c.scored_pairs)} suppressed as NULL`, accent: "#0F766E", tip: "" },
          { label: "Penalized Pairs (ERR > 1.0)", val: fmtNum(c.penalized_pairs), sub: "Subject to Medicare DRG reduction", accent: "#D95F02", tip: "" },
          { label: "Penalized Pair Rate %", val: `${c.penalized_rate_pct.toFixed(2)}%`, sub: "Penalized / Scored pairs", accent: c.penalized_rate_pct >= 50 ? "#D95F02" : "#1B6CA8", tip: "" },
          { label: `${c.condition} Median ERR`, val: c.median_err.toFixed(4), sub: "All scored pairs (hover for wtd ERR)", accent: errColor(c.median_err), tip: `Uncensored Discharge-Weighted ERR: ${c.weighted_err.toFixed(4)} (subject to CMS &lt;11 MNAR suppression)` }
        ];
      }

      document.getElementById("p1-kpis").innerHTML = kpiCards.map(k => `
        <div title="${k.tip}" class="pbi-card p-5 border-t-4 ${k.tip ? "cursor-help" : ""}" style="border-top-color:${k.accent};">
          <div class="text-xs font-semibold uppercase tracking-wide text-slate-500">${k.label}</div>
          <div class="text-3xl font-bold text-slate-900 mt-1.5">${k.val}</div>
          <div class="text-xs text-slate-500 mt-1">${k.sub}</div>
        </div>
      `).join("");

      document.getElementById("p1-condition-bars").innerHTML = DATA.cms_conditions.map(c => {
        const isSel = selectedCondition === "All" || selectedCondition === c.condition;
        const barColor = c.penalized_rate_pct >= 50.0 ? "#D95F02" : "#1B6CA8";
        return `
          <div onclick="selectCondition('${c.condition}')" class="cursor-pointer p-2.5 rounded-lg transition ${isSel ? "bg-white hover:bg-slate-50" : "opacity-40"}">
            <div class="flex items-center justify-between text-sm mb-1.5">
              <div>
                <span class="font-bold text-slate-900">${c.condition}</span>
                <span class="text-xs text-slate-500 ml-2">${c.domain} · ${fmtNum(c.scored_pairs)} scored (${c.scored_coverage_pct.toFixed(1)}%)</span>
              </div>
              <div class="flex items-center gap-3">
                <span class="text-xs text-slate-600">Median ERR: ${errBadge(c.median_err, c.weighted_err)}</span>
                <span class="text-sm font-bold text-slate-900 w-16 text-right">${c.penalized_rate_pct.toFixed(2)}%</span>
              </div>
            </div>
            <div class="relative w-full h-5 bg-slate-100 rounded overflow-hidden">
              <div class="h-full rounded transition-all" style="width:${c.penalized_rate_pct}%; background:${barColor};"></div>
              <div title="50% Penalty Parity Reference Line" class="absolute top-0 bottom-0 border-l-2 border-dashed border-slate-500" style="left:50%;"></div>
            </div>
          </div>
        `;
      }).join("");

      const stateRows = (DATA.cms_states_by_condition[selectedCondition] || [])
        .filter(s => s.scored_pairs >= (selectedCondition === "All" ? 40 : 10))
        .sort((a, b) => b.penalized_rate_pct - a.penalized_rate_pct);

      const topStates = stateRows.slice(0, 6);
      const bottomStates = stateRows.slice(-4);

      document.getElementById("p1-state-title").textContent =
        selectedCondition === "All" ? "US States Ranked by CMS Penalty Rate" : `${selectedCondition}: States Ranked by Penalty Rate`;

      const renderStateRow = (s, isBenchmark) => `
        <tr class="${isBenchmark ? "bg-blue-50/25 hover:bg-blue-50/50" : "hover:bg-slate-50"}">
          <td class="px-3 py-2 font-bold text-slate-900">${s.state}</td>
          <td class="px-3 py-2 text-right text-slate-600">${fmtNum(s.hospitals)}</td>
          <td class="px-3 py-2 text-right text-slate-600">${fmtNum(s.scored_pairs)}</td>
          <td class="px-3 py-2 text-right font-bold" style="color:${s.penalized_rate_pct > 50 ? "#D95F02" : "#1B6CA8"};">${s.penalized_rate_pct.toFixed(1)}%</td>
          <td class="px-3 py-2 text-right">${errBadge(s.median_err, s.weighted_err)}</td>
        </tr>
      `;

      document.getElementById("p1-state-table").innerHTML = `
        <tr class="bg-orange-50/60 border-b border-slate-200"><td colspan="5" class="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-orange-800">Highest Penalty States</td></tr>
        ${topStates.map(s => renderStateRow(s, false)).join("")}
        <tr class="bg-blue-50/70 border-y border-slate-300"><td colspan="5" class="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-blue-800">Lowest Penalty Benchmark States</td></tr>
        ${bottomStates.map(s => renderStateRow(s, true)).join("")}
      `;
    }

    function renderPage2() {
      const u = DATA.uci_overall;
      const kpis = [
        { label: "Total Inpatient Stays", val: fmtNum(u.total_encounters), sub: `${fmtNum(u.unique_patients)} unique patients`, accent: "#1B6CA8" },
        { label: "Eligible Index Admissions", val: fmtNum(u.eligible_index), sub: `Excludes ${fmtNum(u.excluded_stays)} Expired/Hospice/Transfer`, accent: "#0F766E" },
        { label: "30-Day Readmission Rate %", val: `${u.eligible_r30_pct.toFixed(2)}%`, sub: `${fmtNum(u.eligible_r30)} eligible <30d (vs ${u.raw_r30_pct.toFixed(2)}% raw)`, accent: "#D95F02" },
        { label: "ALOS vs. GMLOS (Days)", val: `${u.alos_days.toFixed(2)} d / ${u.gmlos_days.toFixed(2)} d`, sub: "Right-skewed LOS (GMLOS < ALOS)", accent: "#64748B" },
        { label: "In-Hospital Mortality %", val: `${u.mortality_pct.toFixed(2)}%`, sub: "Excluded from readmission denominator", accent: "#334155" }
      ];
      document.getElementById("p2-kpis").innerHTML = kpis.map(k => `
        <div class="pbi-card p-5 border-t-4" style="border-top-color:${k.accent};">
          <div class="text-xs font-semibold uppercase tracking-wide text-slate-500">${k.label}</div>
          <div class="text-2xl font-bold text-slate-900 mt-1.5">${k.val}</div>
          <div class="text-xs text-slate-500 mt-1">${k.sub}</div>
        </div>
      `).join("");

      const maxA1c = 15;
      document.getElementById("p2-a1c-bars").innerHTML = DATA.a1c_stages.map(s => `
        <div>
          <div class="flex justify-between text-xs mb-1">
            <span class="font-semibold text-slate-800">${s.sort_order}. ${s.label} <span class="text-slate-400">(${fmtNum(s.eligible)} stays · ALOS ${s.alos}d)</span></span>
            <span class="font-bold text-slate-900">${s.r30_pct.toFixed(2)}%</span>
          </div>
          <div class="w-full h-4 bg-slate-100 rounded overflow-hidden">
            <div class="h-full rounded" style="width:${(s.r30_pct / maxA1c) * 100}%; background:${s.label === "Not Tested" ? "#D95F02" : "#1B6CA8"};"></div>
          </div>
        </div>
      `).join("");

      document.getElementById("p2-glucose-bars").innerHTML = DATA.glucose_stages.map(s => `
        <div>
          <div class="flex justify-between text-xs mb-0.5">
            <span class="font-semibold text-slate-800">${s.sort_order}. ${s.label}</span>
            <span class="font-bold text-slate-900">${s.r30_pct.toFixed(2)}%</span>
          </div>
          <div class="w-full h-3 bg-slate-100 rounded overflow-hidden">
            <div class="h-full rounded" style="width:${(s.r30_pct / 16) * 100}%; background:#0F766E;"></div>
          </div>
        </div>
      `).join("");

      document.getElementById("p2-age-bars").innerHTML = DATA.age_brackets.map(s => `
        <div class="flex items-center gap-2 text-xs">
          <span class="w-16 font-semibold text-slate-700">${s.label}</span>
          <div class="flex-1 h-2.5 bg-slate-100 rounded overflow-hidden">
            <div class="h-full rounded" style="width:${(s.r30_pct / 15) * 100}%; background:#1B6CA8;"></div>
          </div>
          <span class="w-11 text-right font-bold text-slate-800">${s.r30_pct.toFixed(1)}%</span>
        </div>
      `).join("");

      document.getElementById("p2-diag-table").innerHTML = DATA.diagnosis_drivers.map(d => `
        <tr onclick="drillToDiagnosis('${d.diagnosis_group}')" class="cursor-pointer hover:bg-blue-50/50 transition">
          <td class="px-3 py-2 font-semibold text-slate-900">${d.diagnosis_group}</td>
          <td class="px-3 py-2 text-right text-slate-600">${fmtNum(d.eligible)}</td>
          <td class="px-3 py-2 text-right text-slate-600">${fmtNum(d.r30_count)}</td>
          <td class="px-3 py-2 text-right font-bold" style="color:${d.r30_pct >= 12.0 ? "#D95F02" : "#1B6CA8"};">${d.r30_pct.toFixed(2)}%</td>
          <td class="px-3 py-2 text-right text-slate-600">${d.alos.toFixed(2)} d</td>
          <td class="px-3 py-2 text-right"><span class="px-2 py-0.5 rounded text-xs font-semibold bg-blue-50 text-blue-700">Drill →</span></td>
        </tr>
      `).join("");
    }

    function initPage3Filters() {
      const sel = document.getElementById("p3-diag-filter");
      sel.innerHTML = [
        '<option value="All">All Diagnosis Groups</option>',
        ...DATA.diagnosis_drivers.map(d => `<option value="${d.diagnosis_group}">${d.diagnosis_group}</option>`)
      ].join("");
      sel.value = selectedDiagFilter;
    }

    function renderPage3() {
      const diag = document.getElementById("p3-diag-filter").value;
      const a1c = document.getElementById("p3-a1c-filter").value;
      const rows = DATA.encounters_sample.filter(r =>
        (diag === "All" || r.diagnosis_group === diag) &&
        (a1c === "All" || r.a1c_stage === a1c)
      );

      const cs = DATA.cohort_stats[`${diag}||${a1c}`] || { eligible: 0, r30_count: 0, r30_pct: 0, alos: 0, gmlos: 0 };

      document.getElementById("p3-kpis").innerHTML = [
        { label: "Cohort Eligible Stays", val: fmtNum(cs.eligible), accent: "#1B6CA8" },
        { label: "Cohort 30d Readmit Rate %", val: `${cs.r30_pct.toFixed(2)}%`, accent: "#D95F02" },
        { label: "Cohort ALOS (Days)", val: `${cs.alos.toFixed(2)} d`, accent: "#0F766E" },
        { label: "Cohort GMLOS (Days)", val: `${cs.gmlos.toFixed(2)} d`, accent: "#64748B" }
      ].map(k => `
        <div class="pbi-card p-4 border-l-4" style="border-left-color:${k.accent};">
          <div class="text-xs font-semibold uppercase text-slate-500">${k.label}</div>
          <div class="text-2xl font-bold text-slate-900 mt-1">${k.val}</div>
        </div>
      `).join("");

      document.getElementById("p3-row-count").textContent = `Showing ${Math.min(rows.length, 14)} of ${fmtNum(cs.eligible)} eligible cohort encounters (${fmtNum(cs.r30_count)} readmitted <30d)`;
      document.getElementById("p3-table-body").innerHTML = rows.slice(0, 14).map(r => `
        <tr class="hover:bg-slate-50">
          <td class="px-3 py-2 font-mono text-xs text-slate-700">${r.encounter_id}</td>
          <td class="px-3 py-2 font-mono text-xs text-slate-500">${r.patient_nbr}</td>
          <td class="px-3 py-2 text-slate-700">${r.age_bracket}</td>
          <td class="px-3 py-2 font-semibold text-slate-900">${r.diagnosis_group} <span class="text-xs font-mono text-slate-400">(${r.icd9})</span></td>
          <td class="px-3 py-2">${r.a1c_stage}</td>
          <td class="px-3 py-2">${r.glucose_stage}</td>
          <td class="px-3 py-2 text-right font-semibold">${r.los_days}</td>
          <td class="px-3 py-2 text-right">${r.num_meds}</td>
          <td class="px-3 py-2 text-xs text-slate-600">${r.disposition}</td>
          <td class="px-3 py-2 text-center">${r.readmitted_30d === 1
            ? '<span class="px-2 py-0.5 rounded-full text-xs font-bold bg-orange-100 text-orange-800">YES (&lt;30d)</span>'
            : '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-600">No</span>'}</td>
        </tr>
      `).join("");
    }

    renderPage1();
    renderPage2();
    initPage3Filters();
    renderPage3();
  </script>
</body>
</html>
"""


def main() -> None:
    data = query_dashboard_data(DB_PATH)
    payload = json.dumps(data, ensure_ascii=False)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", payload)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Generated prototype: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
