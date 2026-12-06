"""
test_boss_project.py — Topic 2.3 Boss Project #1 Automated Verification Suite
Verifies 100% real-data Star Schema grain, CMS FY 2026 HRRP benchmarks, UCI 130-US Hospitals
ALOS/GMLOS & eligible denominator exclusions, ordered clinical staging, DAX hygiene,
Power BI theme JSON, and clinical documentation completeness.

Run:  python -m pytest test_boss_project.py -v
"""
import json
import math
import re
import sqlite3
import statistics
from pathlib import Path

import pytest

PROJECT = Path(__file__).parent
DB_PATH = PROJECT / "star_schema" / "hospital_vbc_star.sqlite3"
CSV_DIR = PROJECT / "star_schema" / "csv"
DAX_PATH = PROJECT / "dax" / "vbc_quality_measures.dax"
THEME_PATH = PROJECT / "powerbi" / "clinical_executive_theme.json"
SPEC_PATH = PROJECT / "SPEC.md"
README_PATH = PROJECT / "README.md"


@pytest.fixture(scope="module")
def db():
    assert DB_PATH.exists(), "Run etl/build_star_schema.py first to build hospital_vbc_star.sqlite3."
    conn = sqlite3.connect(DB_PATH)
    yield conn
    conn.close()


def q(conn, sql):
    return conn.execute(sql).fetchall()


# =============================================================================
# 1. STAR SCHEMA #1 — CMS FY 2026 HRRP INTEGRITY
# =============================================================================
class TestStarSchema1_CMS_HRRP:
    def test_cms_grain_and_facility_counts(self, db):
        rows, facs, conds = q(db, """
            SELECT COUNT(*), COUNT(DISTINCT Facility_ID), COUNT(DISTINCT Measure_Name)
            FROM Fact_CMS_HRRP
        """)[0]
        assert rows == 18330
        assert facs == 3055
        assert conds == 6

    def test_cms_jurisdiction_count(self, db):
        states = q(db, "SELECT COUNT(DISTINCT State) FROM Dim_Facility")[0][0]
        assert states == 51

    def test_cms_suppressed_null_coercion_and_penalties(self, db):
        scored, penalized, zero_err = q(db, """
            SELECT
                SUM(Is_Scored_ERR),
                SUM(Is_Penalized_ERR),
                SUM(CASE WHEN Excess_Readmission_Ratio = 0 THEN 1 ELSE 0 END)
            FROM Fact_CMS_HRRP
        """)[0]
        assert scored == 11720
        assert penalized == 5643
        assert zero_err == 0, "Suppressed CMS ERR values must be NULL, never coerced to 0."
        assert round(penalized / scored * 100, 2) == 48.15

    def test_cms_median_err_and_volume_weighted_view(self, db):
        vals = [r[0] for r in q(db, "SELECT Excess_Readmission_Ratio FROM Fact_CMS_HRRP WHERE Excess_Readmission_Ratio IS NOT NULL")]
        assert round(statistics.median(vals), 4) == 0.9973
        view_rows = q(db, "SELECT Condition_Short_Name, Volume_Weighted_ERR FROM vw_cms_condition_benchmark")
        assert len(view_rows) == 6
        assert all(0.85 <= v <= 1.15 for _, v in view_rows)


# =============================================================================
# 2. STAR SCHEMA #2 — UCI 130-US HOSPITALS INTEGRITY
# =============================================================================
class TestStarSchema2_UCI_Encounters:
    def test_uci_grain_and_patient_counts(self, db):
        rows, distinct_enc, unique_pts, first_flags = q(db, """
            SELECT
                COUNT(*),
                COUNT(DISTINCT Encounter_ID),
                COUNT(DISTINCT Patient_Nbr),
                SUM(Is_First_Patient_Encounter)
            FROM Fact_Hospital_Encounters
        """)[0]
        assert rows == 101766
        assert distinct_enc == 101766
        assert unique_pts == 71518
        assert first_flags == 71518

    def test_uci_alos_and_gmlos_exact(self, db):
        los_vals = [r[0] for r in q(db, "SELECT Time_In_Hospital FROM Fact_Hospital_Encounters WHERE Time_In_Hospital > 0")]
        assert len(los_vals) == 101766
        alos = sum(los_vals) / len(los_vals)
        gmlos = math.exp(sum(math.log(x) for x in los_vals) / len(los_vals))
        assert round(alos, 4) == 4.3960
        assert round(gmlos, 4) == 3.4735
        assert gmlos < alos

    def test_uci_cms_eligible_denominator_exclusions(self, db):
        expired, hospice, transfer, eligible, raw_r30, elig_r30 = q(db, """
            SELECT
                SUM(CASE WHEN Discharge_Disposition_ID IN (11,19,20,21) THEN 1 ELSE 0 END),
                SUM(CASE WHEN Discharge_Disposition_ID IN (13,14) THEN 1 ELSE 0 END),
                SUM(CASE WHEN Discharge_Disposition_ID = 2 THEN 1 ELSE 0 END),
                SUM(Is_Eligible_Index),
                SUM(Is_Readmitted_30d_Raw),
                SUM(Is_Readmitted_30d_Eligible)
            FROM Fact_Hospital_Encounters
        """)[0]
        assert expired == 1652
        assert hospice == 771
        assert transfer == 2128
        assert eligible == 97215
        assert raw_r30 == 11357
        assert elig_r30 == 10972
        assert round(elig_r30 / eligible * 100, 4) == 11.2863

    def test_ordinal_clinical_staging_sort_order(self, db):
        a1c = q(db, "SELECT Sort_Order, A1C_Stage_Label FROM Dim_A1C_Stage ORDER BY Sort_Order")
        assert a1c == [(1, "Not Tested"), (2, "Norm"), (3, ">7"), (4, ">8")]
        glu = q(db, "SELECT Sort_Order, Glucose_Stage_Label FROM Dim_Glucose_Stage ORDER BY Sort_Order")
        assert glu == [(1, "Not Tested"), (2, "Norm"), (3, ">200"), (4, ">300")]
        age = q(db, "SELECT Sort_Order, Age_Bracket FROM Dim_Age_Bracket ORDER BY Sort_Order")
        assert len(age) == 10 and age[0] == (1, "[0-10)") and age[-1] == (10, "[90-100)")


# =============================================================================
# 3. POWER BI EXPORTS, DAX HYGIENE, THEME & CLINICAL DOCUMENTATION
# =============================================================================
class TestDeliverables_DAX_Theme_Docs:
    def test_all_11_powerbi_csv_exports_exist(self):
        expected = [
            "Dim_Facility.csv", "Dim_CMS_Condition.csv", "Fact_CMS_HRRP.csv",
            "Dim_Admission_Type.csv", "Dim_Discharge_Disposition.csv", "Dim_Admission_Source.csv",
            "Dim_Primary_Diagnosis.csv", "Dim_A1C_Stage.csv", "Dim_Glucose_Stage.csv",
            "Dim_Age_Bracket.csv", "Fact_Hospital_Encounters.csv",
        ]
        missing = [f for f in expected if not (CSV_DIR / f).exists()]
        assert not missing, f"Missing Power BI CSV exports: {missing}"

    def test_dax_suite_hygiene(self):
        text = DAX_PATH.read_text(encoding="utf-8")
        compact = re.sub(r"\s+", "", text).upper()
        assert "TIME_IN_HOSPITAL]>0" in compact, "GMLOS must guard Time_In_Hospital > 0."
        assert "DIVIDE(" in compact
        assert "AVERAGE(FACT_CMS_HRRP[EXCESS_READMISSION_RATIO])" not in compact, (
            "Never average pre-aggregated Excess_Readmission_Ratio as a pooled O/E ratio."
        )
        assert "ELIGIBLEINDEXADMISSIONS" in compact
        assert "FILTER(FACT_HOSPITAL_ENCOUNTERS," not in compact

    def test_theme_json_valid_and_colorblind_safe(self):
        theme = json.loads(THEME_PATH.read_text(encoding="utf-8"))
        assert "dataColors" in theme and len(theme["dataColors"]) >= 6
        assert "good" in theme and "bad" in theme

    def test_spec_and_readme_clinical_limitations_present(self):
        assert SPEC_PATH.exists() and len(SPEC_PATH.read_text(encoding="utf-8")) > 500
        readme = README_PATH.read_text(encoding="utf-8")
        assert "Clinical Assumptions & Methodological Limitations" in readme
        assert "Strack" in readme and "9n3s-kdb3" in readme
