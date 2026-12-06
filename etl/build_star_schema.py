"""
build_star_schema.py — Topic 2.3 Boss Project #1 ETL Pipeline
Builds two decoupled Kimball Star Schemas from 100% real public US hospital data:
  1. Fact_CMS_HRRP (CMS FY 2026 HRRP, 18,330 rows = 3,055 facilities x 6 conditions)
  2. Fact_Hospital_Encounters (UCI 130-US Hospitals, 101,766 encounters / 71,518 patients)

Outputs:
  - star_schema/hospital_vbc_star.sqlite3  (SQLite 3 Star Schema + executive views)
  - star_schema/csv/*.csv                  (Power BI Desktop-ready Fact & Dim CSVs)
"""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "raw_data"
OUT_DIR = PROJECT_DIR / "star_schema"
CSV_DIR = OUT_DIR / "csv"
DB_PATH = OUT_DIR / "hospital_vbc_star.sqlite3"

CMS_SUPPRESSED = {"", "not available", "too few to report", "n/a", "na"}
EXPIRED_IDS = {11, 19, 20, 21}
HOSPICE_IDS = {13, 14}
TRANSFER_IDS = {2}
INELIGIBLE_IDS = EXPIRED_IDS | HOSPICE_IDS | TRANSFER_IDS

CMS_CONDITION_META = {
    "READM-30-AMI-HRRP": ("AMI", "Cardiovascular"),
    "READM-30-CABG-HRRP": ("CABG", "Cardiovascular Surgery"),
    "READM-30-COPD-HRRP": ("COPD", "Pulmonary"),
    "READM-30-HF-HRRP": ("Heart Failure", "Cardiovascular"),
    "READM-30-HIP-KNEE-HRRP": ("Hip/Knee Arthroplasty", "Orthopedics"),
    "READM-30-PN-HRRP": ("Pneumonia", "Infectious / Pulmonary"),
}

A1C_MAP = {
    "None": (1, "Not Tested"),
    "Norm": (2, "Norm"),
    ">7": (3, ">7"),
    ">8": (4, ">8"),
}

GLU_MAP = {
    "None": (1, "Not Tested"),
    "Norm": (2, "Norm"),
    ">200": (3, ">200"),
    ">300": (4, ">300"),
}

AGE_ORDER = [
    "[0-10)", "[10-20)", "[20-30)", "[30-40)", "[40-50)",
    "[50-60)", "[60-70)", "[70-80)", "[80-90)", "[90-100)",
]


def _parse_cms_float(val: str) -> float | None:
    s = (val or "").strip()
    if s.lower() in CMS_SUPPRESSED:
        return None
    return float(s)


def _parse_cms_int(val: str) -> int | None:
    f = _parse_cms_float(val)
    return int(round(f)) if f is not None else None


def _classify_icd9(code: str) -> str:
    """Map UCI primary ICD-9 code (diag_1) into standard Strack et al. (2014) clinical groups."""
    c = (code or "").strip()
    if not c or c == "?":
        return "Unknown / Missing"
    if c.startswith(("V", "E")):
        return "External / Supplementary"
    try:
        num = float(c)
    except ValueError:
        return "Other"
    if 390 <= num <= 459 or num == 785:
        return "Circulatory"
    if 460 <= num <= 519 or num == 786:
        return "Respiratory"
    if 520 <= num <= 579 or num == 787:
        return "Digestive"
    if 250 <= num < 251:
        return "Diabetes"
    if 800 <= num <= 999:
        return "Injury & Poisoning"
    if 710 <= num <= 739:
        return "Musculoskeletal"
    if 580 <= num <= 629 or num == 788:
        return "Genitourinary"
    if 140 <= num <= 239:
        return "Neoplasms"
    return "Other"


def _parse_ids_mapping(path: Path) -> dict[str, dict[int, str]]:
    """Parse the 3-section IDS_mapping.csv lookup file."""
    sections: dict[str, dict[int, str]] = {}
    current: str | None = None
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        for row in reader:
            if not row or (not row[0].strip() and (len(row) < 2 or not row[1].strip())):
                continue
            k, v = row[0].strip(), (row[1].strip() if len(row) > 1 else "")
            if k in ("admission_type_id", "discharge_disposition_id", "admission_source_id"):
                current = k
                sections[current] = {}
                continue
            if current and k.isdigit():
                sections[current][int(k)] = v if v and v.upper() != "NULL" else "Unknown / Not Reported"
    return sections


def _export_table_to_csv(conn: sqlite3.Connection, table_name: str, out_path: Path) -> int:
    cur = conn.execute(f"SELECT * FROM {table_name}")
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(cols)
        writer.writerows(rows)
    return len(rows)


def build_all() -> dict[str, int]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CSV_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    # -------------------------------------------------------------------------
    # STAR SCHEMA 1: CMS FY 2026 HRRP
    # -------------------------------------------------------------------------
    conn.executescript("""
        CREATE TABLE Dim_Facility (
            Facility_ID       TEXT PRIMARY KEY,
            Facility_Name     TEXT NOT NULL,
            State             TEXT NOT NULL,
            Jurisdiction_Type TEXT NOT NULL
        );

        CREATE TABLE Dim_CMS_Condition (
            Measure_Name         TEXT PRIMARY KEY,
            Condition_Short_Name TEXT NOT NULL,
            Clinical_Domain      TEXT NOT NULL
        );

        CREATE TABLE Fact_CMS_HRRP (
            Facility_ID               TEXT NOT NULL,
            Measure_Name              TEXT NOT NULL,
            Number_of_Discharges      INTEGER,
            Excess_Readmission_Ratio  REAL,
            Predicted_Readmission_Rate REAL,
            Expected_Readmission_Rate REAL,
            Number_of_Readmissions    INTEGER,
            Footnote                  TEXT,
            Start_Date                TEXT,
            End_Date                  TEXT,
            Is_Scored_ERR             INTEGER NOT NULL,
            Is_Penalized_ERR          INTEGER NOT NULL,
            PRIMARY KEY (Facility_ID, Measure_Name),
            FOREIGN KEY (Facility_ID) REFERENCES Dim_Facility(Facility_ID),
            FOREIGN KEY (Measure_Name) REFERENCES Dim_CMS_Condition(Measure_Name)
        );
    """)

    facilities: dict[str, tuple[str, str, str, str]] = {}
    conditions: dict[str, tuple[str, str, str]] = {}
    cms_rows: list[tuple] = []

    with open(RAW_DIR / "cms_hrrp_fy2026.csv", newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            fid = r["Facility ID"].strip()
            fname = r["Facility Name"].strip()
            state = r["State"].strip()
            mname = r["Measure Name"].strip()

            if fid not in facilities:
                jtype = "Federal District" if state == "DC" else "US State"
                facilities[fid] = (fid, fname, state, jtype)

            if mname not in conditions:
                short, domain = CMS_CONDITION_META.get(mname, (mname, "Other"))
                conditions[mname] = (mname, short, domain)

            discharges = _parse_cms_int(r["Number of Discharges"])
            err = _parse_cms_float(r["Excess Readmission Ratio"])
            pred = _parse_cms_float(r["Predicted Readmission Rate"])
            exp = _parse_cms_float(r["Expected Readmission Rate"])
            readm = _parse_cms_int(r["Number of Readmissions"])
            footnote = (r["Footnote"] or "").strip() or None
            is_scored = 1 if err is not None else 0
            is_penalized = 1 if (err is not None and err > 1.0) else 0

            cms_rows.append((
                fid, mname, discharges, err, pred, exp, readm,
                footnote, r["Start Date"].strip(), r["End Date"].strip(),
                is_scored, is_penalized,
            ))

    conn.executemany("INSERT INTO Dim_Facility VALUES (?, ?, ?, ?)", facilities.values())
    conn.executemany("INSERT INTO Dim_CMS_Condition VALUES (?, ?, ?)", conditions.values())
    conn.executemany(
        "INSERT INTO Fact_CMS_HRRP VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        cms_rows,
    )

    # -------------------------------------------------------------------------
    # STAR SCHEMA 2: UCI 130-US HOSPITALS INPATIENT ENCOUNTERS
    # -------------------------------------------------------------------------
    ids_map = _parse_ids_mapping(RAW_DIR / "IDS_mapping.csv")

    conn.executescript("""
        CREATE TABLE Dim_Admission_Type (
            Admission_Type_ID   INTEGER PRIMARY KEY,
            Admission_Type_Desc TEXT NOT NULL
        );

        CREATE TABLE Dim_Discharge_Disposition (
            Discharge_Disposition_ID   INTEGER PRIMARY KEY,
            Discharge_Disposition_Desc TEXT NOT NULL,
            Exclusion_Category         TEXT NOT NULL
        );

        CREATE TABLE Dim_Admission_Source (
            Admission_Source_ID   INTEGER PRIMARY KEY,
            Admission_Source_Desc TEXT NOT NULL
        );

        CREATE TABLE Dim_Primary_Diagnosis (
            Primary_Diag_Key       INTEGER PRIMARY KEY,
            Primary_Diagnosis_Group TEXT NOT NULL UNIQUE
        );

        CREATE TABLE Dim_A1C_Stage (
            A1C_Stage_Key   INTEGER PRIMARY KEY,
            A1C_Stage_Label TEXT NOT NULL UNIQUE,
            Sort_Order      INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE Dim_Glucose_Stage (
            Glucose_Stage_Key   INTEGER PRIMARY KEY,
            Glucose_Stage_Label TEXT NOT NULL UNIQUE,
            Sort_Order          INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE Dim_Age_Bracket (
            Age_Bracket_Key INTEGER PRIMARY KEY,
            Age_Bracket     TEXT NOT NULL UNIQUE,
            Sort_Order      INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE Fact_Hospital_Encounters (
            Encounter_ID              INTEGER PRIMARY KEY,
            Patient_Nbr               INTEGER NOT NULL,
            Admission_Type_ID         INTEGER NOT NULL,
            Discharge_Disposition_ID  INTEGER NOT NULL,
            Admission_Source_ID       INTEGER NOT NULL,
            Primary_Diag_Key          INTEGER NOT NULL,
            A1C_Stage_Key             INTEGER NOT NULL,
            Glucose_Stage_Key         INTEGER NOT NULL,
            Age_Bracket_Key           INTEGER NOT NULL,
            Primary_ICD9_Raw          TEXT NOT NULL,
            Time_In_Hospital          INTEGER NOT NULL,
            Num_Lab_Procedures        INTEGER NOT NULL,
            Num_Procedures            INTEGER NOT NULL,
            Num_Medications           INTEGER NOT NULL,
            Number_Diagnoses          INTEGER NOT NULL,
            Insulin_Status            TEXT NOT NULL,
            Medication_Changed        TEXT NOT NULL,
            Readmitted_Raw            TEXT NOT NULL,
            Is_Eligible_Index         INTEGER NOT NULL,
            Is_Readmitted_30d_Raw     INTEGER NOT NULL,
            Is_Readmitted_30d_Eligible INTEGER NOT NULL,
            Is_Expired                INTEGER NOT NULL,
            Is_First_Patient_Encounter INTEGER NOT NULL,
            FOREIGN KEY (Admission_Type_ID) REFERENCES Dim_Admission_Type(Admission_Type_ID),
            FOREIGN KEY (Discharge_Disposition_ID) REFERENCES Dim_Discharge_Disposition(Discharge_Disposition_ID),
            FOREIGN KEY (Admission_Source_ID) REFERENCES Dim_Admission_Source(Admission_Source_ID),
            FOREIGN KEY (Primary_Diag_Key) REFERENCES Dim_Primary_Diagnosis(Primary_Diag_Key),
            FOREIGN KEY (A1C_Stage_Key) REFERENCES Dim_A1C_Stage(A1C_Stage_Key),
            FOREIGN KEY (Glucose_Stage_Key) REFERENCES Dim_Glucose_Stage(Glucose_Stage_Key),
            FOREIGN KEY (Age_Bracket_Key) REFERENCES Dim_Age_Bracket(Age_Bracket_Key)
        );
    """)

    # Populate lookup dims
    for aid, desc in sorted(ids_map["admission_type_id"].items()):
        conn.execute("INSERT INTO Dim_Admission_Type VALUES (?, ?)", (aid, desc))

    for did, desc in sorted(ids_map["discharge_disposition_id"].items()):
        if did in EXPIRED_IDS:
            excl = "Excluded - Expired"
        elif did in HOSPICE_IDS:
            excl = "Excluded - Hospice"
        elif did in TRANSFER_IDS:
            excl = "Excluded - Short-Term Transfer"
        else:
            excl = "Eligible Index Discharge"
        conn.execute("INSERT INTO Dim_Discharge_Disposition VALUES (?, ?, ?)", (did, desc, excl))

    for sid, desc in sorted(ids_map["admission_source_id"].items()):
        conn.execute("INSERT INTO Dim_Admission_Source VALUES (?, ?)", (sid, desc))

    for order, label in sorted(A1C_MAP.values()):
        conn.execute("INSERT INTO Dim_A1C_Stage VALUES (?, ?, ?)", (order, label, order))

    for order, label in sorted(GLU_MAP.values()):
        conn.execute("INSERT INTO Dim_Glucose_Stage VALUES (?, ?, ?)", (order, label, order))

    age_key_map = {bracket: idx for idx, bracket in enumerate(AGE_ORDER, start=1)}
    for bracket, idx in age_key_map.items():
        conn.execute("INSERT INTO Dim_Age_Bracket VALUES (?, ?, ?)", (idx, bracket, idx))

    # First pass: determine earliest encounter_id per patient_nbr & collect diagnosis groups
    raw_encounters: list[dict[str, str]] = []
    first_enc_by_patient: dict[int, int] = {}
    diag_groups: dict[str, int] = {}

    with open(RAW_DIR / "diabetic_data.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            eid = int(r["encounter_id"])
            pnbr = int(r["patient_nbr"])
            if pnbr not in first_enc_by_patient or eid < first_enc_by_patient[pnbr]:
                first_enc_by_patient[pnbr] = eid
            dgrp = _classify_icd9(r["diag_1"])
            if dgrp not in diag_groups:
                diag_groups[dgrp] = len(diag_groups) + 1
            raw_encounters.append(r)

    for grp, key in sorted(diag_groups.items(), key=lambda kv: kv[1]):
        conn.execute("INSERT INTO Dim_Primary_Diagnosis VALUES (?, ?)", (key, grp))

    # Ensure any unmapped IDs in raw data are safely registered in lookup dims
    known_adm = set(ids_map["admission_type_id"].keys())
    known_dis = set(ids_map["discharge_disposition_id"].keys())
    known_src = set(ids_map["admission_source_id"].keys())

    fact_enc_rows: list[tuple] = []
    for r in raw_encounters:
        eid = int(r["encounter_id"])
        pnbr = int(r["patient_nbr"])
        aid = int(r["admission_type_id"])
        did = int(r["discharge_disposition_id"])
        sid = int(r["admission_source_id"])

        if aid not in known_adm:
            conn.execute("INSERT INTO Dim_Admission_Type VALUES (?, ?)", (aid, "Unmapped"))
            known_adm.add(aid)
        if did not in known_dis:
            conn.execute(
                "INSERT INTO Dim_Discharge_Disposition VALUES (?, ?, ?)",
                (did, "Unmapped", "Eligible Index Discharge"),
            )
            known_dis.add(did)
        if sid not in known_src:
            conn.execute("INSERT INTO Dim_Admission_Source VALUES (?, ?)", (sid, "Unmapped"))
            known_src.add(sid)

        dgrp = _classify_icd9(r["diag_1"])
        dkey = diag_groups[dgrp]
        a1c_key = A1C_MAP.get(r["A1Cresult"].strip(), (1, "Not Tested"))[0]
        glu_key = GLU_MAP.get(r["max_glu_serum"].strip(), (1, "Not Tested"))[0]
        age_key = age_key_map[r["age"].strip()]

        is_elig = 0 if did in INELIGIBLE_IDS else 1
        is_r30_raw = 1 if r["readmitted"].strip() == "<30" else 0
        is_r30_elig = 1 if (is_r30_raw == 1 and is_elig == 1) else 0
        is_exp = 1 if did in EXPIRED_IDS else 0
        is_first = 1 if eid == first_enc_by_patient[pnbr] else 0

        fact_enc_rows.append((
            eid, pnbr, aid, did, sid, dkey, a1c_key, glu_key, age_key,
            r["diag_1"].strip(),
            int(r["time_in_hospital"]),
            int(r["num_lab_procedures"]),
            int(r["num_procedures"]),
            int(r["num_medications"]),
            int(r["number_diagnoses"]),
            r["insulin"].strip(),
            r["change"].strip(),
            r["readmitted"].strip(),
            is_elig, is_r30_raw, is_r30_elig, is_exp, is_first,
        ))

    conn.executemany(
        "INSERT INTO Fact_Hospital_Encounters VALUES (" + ", ".join("?" * 23) + ")",
        fact_enc_rows,
    )

    # Analytical summary SQL views
    conn.executescript("""
        CREATE VIEW vw_cms_condition_benchmark AS
        SELECT
            c.Condition_Short_Name,
            c.Clinical_Domain,
            COUNT(*) AS Total_Facility_Pairs,
            SUM(f.Is_Scored_ERR) AS Scored_Pairs,
            SUM(f.Is_Penalized_ERR) AS Penalized_Pairs,
            ROUND(100.0 * SUM(f.Is_Penalized_ERR) / NULLIF(SUM(f.Is_Scored_ERR), 0), 2) AS Penalized_Rate_Pct,
            ROUND(
                SUM(CASE WHEN f.Number_of_Discharges IS NOT NULL AND f.Predicted_Readmission_Rate IS NOT NULL
                         THEN f.Number_of_Discharges * f.Predicted_Readmission_Rate END)
                / NULLIF(SUM(CASE WHEN f.Number_of_Discharges IS NOT NULL AND f.Expected_Readmission_Rate IS NOT NULL
                         THEN f.Number_of_Discharges * f.Expected_Readmission_Rate END), 0),
                4
            ) AS Volume_Weighted_ERR
        FROM Fact_CMS_HRRP f
        JOIN Dim_CMS_Condition c ON c.Measure_Name = f.Measure_Name
        GROUP BY c.Condition_Short_Name, c.Clinical_Domain;

        CREATE VIEW vw_uci_a1c_readmission AS
        SELECT
            a.Sort_Order,
            a.A1C_Stage_Label,
            COUNT(*) AS Total_Encounters,
            SUM(f.Is_Eligible_Index) AS Eligible_Index_Encounters,
            SUM(f.Is_Readmitted_30d_Eligible) AS Eligible_30d_Readmissions,
            ROUND(100.0 * SUM(f.Is_Readmitted_30d_Eligible) / NULLIF(SUM(f.Is_Eligible_Index), 0), 2) AS Readmission_Rate_Pct,
            ROUND(AVG(f.Time_In_Hospital), 2) AS ALOS_Days
        FROM Fact_Hospital_Encounters f
        JOIN Dim_A1C_Stage a ON a.A1C_Stage_Key = f.A1C_Stage_Key
        GROUP BY a.Sort_Order, a.A1C_Stage_Label
        ORDER BY a.Sort_Order;
    """)

    conn.commit()

    tables = [
        "Dim_Facility", "Dim_CMS_Condition", "Fact_CMS_HRRP",
        "Dim_Admission_Type", "Dim_Discharge_Disposition", "Dim_Admission_Source",
        "Dim_Primary_Diagnosis", "Dim_A1C_Stage", "Dim_Glucose_Stage",
        "Dim_Age_Bracket", "Fact_Hospital_Encounters",
    ]
    counts = {t: _export_table_to_csv(conn, t, CSV_DIR / f"{t}.csv") for t in tables}
    conn.close()
    return counts


if __name__ == "__main__":
    summary = build_all()
    print("Star Schema Build Complete:")
    for tbl, cnt in summary.items():
        print(f"  {tbl:<28s} {cnt:>8,d} rows")
