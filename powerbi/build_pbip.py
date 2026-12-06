"""
build_pbip.py — Official Dual-Skill PBIP Generator
Follows both Microsoft skills strictly:
  - semantic-model-authoring (TMDL: database <GUID>, compatibilityLevel 1702,
    expressions.tmdl DataFolder, decimal types, hidden FKs, sortByColumn,
    measures hosted on home Fact tables with /// docs & ``` DAX, zero lineageTag/PBI_*)
  - powerbi-report-cli (PBIR: CLI-scaffolded shell + Fluent2 base theme +
    cache-busted custom theme, 1920x1080 pages, native textbox paragraphs,
    multi-value cardVisual with Data role, pivotTable summary matrices,
    tableEx detail queue, Drillthrough pageBinding + Back actionButton)
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
CSV_DIR = PROJECT_DIR / "star_schema" / "csv"
BASE_THEME_ASSET = Path(
    r"C:\Users\Abdo\.gemini\config\skills\powerbi-report-cli\references\design\assets\base.json"
)
CLI_CMD = r"C:\Users\Abdo\AppData\Roaming\npm\powerbi-report-author.cmd"

REPORT_NAME = "Hospital_VBC_Readmissions_360"
PBIP_FILE = HERE / f"{REPORT_NAME}.pbip"
SM_DIR = HERE / f"{REPORT_NAME}.SemanticModel"
RPT_DIR = HERE / f"{REPORT_NAME}.Report"

THEME_FILENAME = "ClinicalExecutive-2026a1b2.json"


def _uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"hospital_vbc_360.{seed}"))


def _hex(seed: str, length: int = 20) -> str:
    return hashlib.sha1(f"hospital_vbc_360.{seed}".encode("utf-8")).hexdigest()[:length]


def _write_json(path: Path, obj: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


# =============================================================================
# 1. SEMANTIC MODEL SCHEMA (semantic-model-authoring Tier 2 TMDL)
# =============================================================================
# Tuple: (column_name, tmdl_type [int64|decimal|string], is_hidden_fk_or_sort, data_category)
TABLE_SCHEMAS: dict[str, list[tuple[str, str, bool, str | None]]] = {
    "Dim_Facility": [
        ("Facility_ID", "string", False, None),
        ("Facility_Name", "string", False, None),
        ("State", "string", False, "StateOrProvince"),
        ("Jurisdiction_Type", "string", False, None),
    ],
    "Dim_CMS_Condition": [
        ("Measure_Name", "string", False, None),
        ("Condition_Short_Name", "string", False, None),
        ("Clinical_Domain", "string", False, None),
    ],
    "Fact_CMS_HRRP": [
        ("Facility_ID", "string", True, None),
        ("Measure_Name", "string", True, None),
        ("Number_of_Discharges", "int64", False, None),
        ("Excess_Readmission_Ratio", "decimal", False, None),
        ("Predicted_Readmission_Rate", "decimal", False, None),
        ("Expected_Readmission_Rate", "decimal", False, None),
        ("Number_of_Readmissions", "int64", False, None),
        ("Footnote", "string", False, None),
        ("Start_Date", "string", False, None),
        ("End_Date", "string", False, None),
        ("Is_Scored_ERR", "int64", False, None),
        ("Is_Penalized_ERR", "int64", False, None),
    ],
    "Dim_Admission_Type": [
        ("Admission_Type_ID", "int64", False, None),
        ("Admission_Type_Desc", "string", False, None),
    ],
    "Dim_Discharge_Disposition": [
        ("Discharge_Disposition_ID", "int64", False, None),
        ("Discharge_Disposition_Desc", "string", False, None),
        ("Exclusion_Category", "string", False, None),
    ],
    "Dim_Admission_Source": [
        ("Admission_Source_ID", "int64", False, None),
        ("Admission_Source_Desc", "string", False, None),
    ],
    "Dim_Primary_Diagnosis": [
        ("Primary_Diag_Key", "int64", False, None),
        ("Primary_Diagnosis_Group", "string", False, None),
    ],
    "Dim_A1C_Stage": [
        ("A1C_Stage_Key", "int64", False, None),
        ("A1C_Stage_Label", "string", False, None),
        ("Sort_Order", "int64", True, None),
    ],
    "Dim_Glucose_Stage": [
        ("Glucose_Stage_Key", "int64", False, None),
        ("Glucose_Stage_Label", "string", False, None),
        ("Sort_Order", "int64", True, None),
    ],
    "Dim_Age_Bracket": [
        ("Age_Bracket_Key", "int64", False, None),
        ("Age_Bracket", "string", False, None),
        ("Sort_Order", "int64", True, None),
    ],
    "Fact_Hospital_Encounters": [
        ("Encounter_ID", "int64", False, None),
        ("Patient_Nbr", "int64", False, None),
        ("Admission_Type_ID", "int64", True, None),
        ("Discharge_Disposition_ID", "int64", True, None),
        ("Admission_Source_ID", "int64", True, None),
        ("Primary_Diag_Key", "int64", True, None),
        ("A1C_Stage_Key", "int64", True, None),
        ("Glucose_Stage_Key", "int64", True, None),
        ("Age_Bracket_Key", "int64", True, None),
        ("Primary_ICD9_Raw", "string", False, None),
        ("Time_In_Hospital", "int64", False, None),
        ("Num_Lab_Procedures", "int64", False, None),
        ("Num_Procedures", "int64", False, None),
        ("Num_Medications", "int64", False, None),
        ("Number_Diagnoses", "int64", False, None),
        ("Insulin_Status", "string", False, None),
        ("Medication_Changed", "string", False, None),
        ("Readmitted_Raw", "string", False, None),
        ("Is_Eligible_Index", "int64", False, None),
        ("Is_Readmitted_30d_Raw", "int64", False, None),
        ("Is_Readmitted_30d_Eligible", "int64", False, None),
        ("Is_Expired", "int64", False, None),
        ("Is_First_Patient_Encounter", "int64", False, None),
    ],
}

TABLE_DESCRIPTIONS = {
    "Dim_Facility": "Medicare acute-care facilities across 51 US jurisdictions (50 states + DC).",
    "Dim_CMS_Condition": "Six official CMS FY 2026 Hospital Readmissions Reduction Program clinical cohorts.",
    "Fact_CMS_HRRP": "CMS FY 2026 HRRP benchmarks at 1 row per Medicare Facility x CMS Condition (18,330 pairs; 11,720 scored).",
    "Dim_Admission_Type": "UCI encounter admission urgency lookup mapped from IDS_mapping.csv.",
    "Dim_Discharge_Disposition": "UCI discharge destination lookup with CMS HRRP denominator exclusion category.",
    "Dim_Admission_Source": "UCI clinical referral/admission source lookup mapped from IDS_mapping.csv.",
    "Dim_Primary_Diagnosis": "Principal ICD-9-CM diagnosis grouped per Strack et al. (2014) clinical taxonomy.",
    "Dim_A1C_Stage": "Ordered inpatient HbA1c measurement stage (Sort_Order 1-4).",
    "Dim_Glucose_Stage": "Ordered serum glucose measurement stage (Sort_Order 1-4).",
    "Dim_Age_Bracket": "Ordered 10-year patient age brackets (Sort_Order 1-10).",
    "Fact_Hospital_Encounters": "UCI 130-US Hospitals inpatient encounters at 1 row per Encounter_ID (101,766 stays; 71,518 patients).",
}

SORT_BY_COLUMN_MAP = {
    ("Dim_A1C_Stage", "A1C_Stage_Label"): "Sort_Order",
    ("Dim_Glucose_Stage", "Glucose_Stage_Label"): "Sort_Order",
    ("Dim_Age_Bracket", "Age_Bracket"): "Sort_Order",
}

PQ_TYPE_MAP = {
    "int64": "Int64.Type",
    "decimal": "type number",
    "string": "type text",
}

# 9 Single-direction relationships (2 for Star 1, 7 for Star 2 — zero cross-star links)
RELATIONSHIPS = [
    ("Fact_CMS_HRRP to Dim_Facility", "Fact_CMS_HRRP", "Facility_ID", "Dim_Facility", "Facility_ID"),
    ("Fact_CMS_HRRP to Dim_CMS_Condition", "Fact_CMS_HRRP", "Measure_Name", "Dim_CMS_Condition", "Measure_Name"),
    ("Fact_Hospital_Encounters to Dim_Admission_Type", "Fact_Hospital_Encounters", "Admission_Type_ID", "Dim_Admission_Type", "Admission_Type_ID"),
    ("Fact_Hospital_Encounters to Dim_Discharge_Disposition", "Fact_Hospital_Encounters", "Discharge_Disposition_ID", "Dim_Discharge_Disposition", "Discharge_Disposition_ID"),
    ("Fact_Hospital_Encounters to Dim_Admission_Source", "Fact_Hospital_Encounters", "Admission_Source_ID", "Dim_Admission_Source", "Admission_Source_ID"),
    ("Fact_Hospital_Encounters to Dim_Primary_Diagnosis", "Fact_Hospital_Encounters", "Primary_Diag_Key", "Dim_Primary_Diagnosis", "Primary_Diag_Key"),
    ("Fact_Hospital_Encounters to Dim_A1C_Stage", "Fact_Hospital_Encounters", "A1C_Stage_Key", "Dim_A1C_Stage", "A1C_Stage_Key"),
    ("Fact_Hospital_Encounters to Dim_Glucose_Stage", "Fact_Hospital_Encounters", "Glucose_Stage_Key", "Dim_Glucose_Stage", "Glucose_Stage_Key"),
    ("Fact_Hospital_Encounters to Dim_Age_Bracket", "Fact_Hospital_Encounters", "Age_Bracket_Key", "Dim_Age_Bracket", "Age_Bracket_Key"),
]

# Measures hosted on their home Fact tables (per modeling-guidelines.md)
# Tuple: (name, description, folder, formatString, dax_lines)
CMS_MEASURES: list[tuple[str, str, str, str, list[str]]] = [
    (
        "CMS Total Hospitals",
        "Distinct count of US Medicare acute-care facilities in the current filter context.",
        "01. CMS HRRP",
        "#,##0",
        ["DISTINCTCOUNT(Fact_CMS_HRRP[Facility_ID])"],
    ),
    (
        "CMS Total Facility-Condition Pairs",
        "Total facility-condition evaluation rows including suppressed pairs.",
        "01. CMS HRRP",
        "#,##0",
        ["COUNTROWS(Fact_CMS_HRRP)"],
    ),
    (
        "CMS Scored Pairs",
        "Facility-condition pairs with a non-null Excess Readmission Ratio (11,720 nationally).",
        "01. CMS HRRP",
        "#,##0",
        [
            "CALCULATE(",
            "\tCOUNTROWS(Fact_CMS_HRRP),",
            "\tFact_CMS_HRRP[Is_Scored_ERR] = 1",
            ")",
        ],
    ),
    (
        "CMS Scored Hospital Coverage %",
        "Share of Medicare hospitals with a scored (non-suppressed) ERR for the active condition.",
        "01. CMS HRRP",
        "0.00%",
        ["DIVIDE([CMS Scored Pairs], [CMS Total Hospitals], 0)"],
    ),
    (
        "CMS Penalized Pairs (ERR > 1.0)",
        "Scored pairs exceeding the 1.0000 national benchmark and subject to DRG payment penalties.",
        "01. CMS HRRP",
        "#,##0",
        [
            "CALCULATE(",
            "\tCOUNTROWS(Fact_CMS_HRRP),",
            "\tFact_CMS_HRRP[Is_Penalized_ERR] = 1",
            ")",
        ],
    ),
    (
        "CMS Penalized Pair Rate %",
        "Percentage of scored facility-condition pairs with Excess Readmission Ratio > 1.0000.",
        "01. CMS HRRP",
        "0.00%",
        ["DIVIDE([CMS Penalized Pairs (ERR > 1.0)], [CMS Scored Pairs], 0)"],
    ),
    (
        "CMS Median ERR",
        "Primary unbiased ERR across all 11,720 scored pairs (immune to CMS <11 readmission MNAR discharge suppression).",
        "01. CMS HRRP",
        "0.0000",
        [
            "CALCULATE(",
            "\tMEDIAN(Fact_CMS_HRRP[Excess_Readmission_Ratio]),",
            "\tFact_CMS_HRRP[Is_Scored_ERR] = 1",
            ")",
        ],
    ),
    (
        "CMS Uncensored Discharge-Weighted ERR",
        "Tooltip-only pooled Predicted/Expected ratio on uncensored pairs (n=8,037); biased upward by CMS <11 small-cell MNAR suppression.",
        "01. CMS HRRP",
        "0.0000",
        [
            "VAR WeightedPredicted =",
            "\tCALCULATE(",
            "\t\tSUMX(",
            "\t\t\tFact_CMS_HRRP,",
            "\t\t\tFact_CMS_HRRP[Number_of_Discharges] * Fact_CMS_HRRP[Predicted_Readmission_Rate]",
            "\t\t),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Number_of_Discharges]),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Predicted_Readmission_Rate]),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Expected_Readmission_Rate])",
            "\t)",
            "VAR WeightedExpected =",
            "\tCALCULATE(",
            "\t\tSUMX(",
            "\t\t\tFact_CMS_HRRP,",
            "\t\t\tFact_CMS_HRRP[Number_of_Discharges] * Fact_CMS_HRRP[Expected_Readmission_Rate]",
            "\t\t),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Number_of_Discharges]),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Predicted_Readmission_Rate]),",
            "\t\tNOT ISBLANK(Fact_CMS_HRRP[Expected_Readmission_Rate])",
            "\t)",
            "RETURN",
            "\tDIVIDE(WeightedPredicted, WeightedExpected, BLANK())",
        ],
    ),
    (
        "CMS ERR Color Hex",
        "Hidden semantic color driver implementing exact Medicare HRRP penalty bands (<=1.0000 Blue, 1.0001-1.1000 Amber, >1.1000 Vermilion).",
        "01. CMS HRRP",
        "@",
        [
            "SWITCH(",
            "\tTRUE(),",
            "\tISBLANK([CMS Median ERR]), \"#64748B\",",
            "\t[CMS Median ERR] <= 1.0000, \"#1B6CA8\",",
            "\t[CMS Median ERR] <= 1.1000, \"#D97706\",",
            "\t\"#D95F02\"",
            ")",
        ],
    ),
]

UCI_MEASURES: list[tuple[str, str, str, str, list[str]]] = [
    (
        "Total Inpatient Encounters",
        "Total inpatient encounters across all 130 US hospitals (101,766 stays).",
        "02. UCI Clinical Quality",
        "#,##0",
        ["COUNTROWS(Fact_Hospital_Encounters)"],
    ),
    (
        "Unique Patients",
        "Distinct patient count (71,518 unique patients across 101,766 encounters).",
        "02. UCI Clinical Quality",
        "#,##0",
        ["DISTINCTCOUNT(Fact_Hospital_Encounters[Patient_Nbr])"],
    ),
    (
        "Eligible Index Admissions",
        "CMS-aligned eligible index discharges excluding Expired, Hospice, and Short-Term Transfers.",
        "02. UCI Clinical Quality",
        "#,##0",
        [
            "CALCULATE(",
            "\tCOUNTROWS(Fact_Hospital_Encounters),",
            "\tFact_Hospital_Encounters[Is_Eligible_Index] = 1",
            ")",
        ],
    ),
    (
        "In-Hospital Deaths",
        "Encounters ending in inpatient expiration (excluded from readmission denominator).",
        "02. UCI Clinical Quality",
        "#,##0",
        [
            "CALCULATE(",
            "\tCOUNTROWS(Fact_Hospital_Encounters),",
            "\tFact_Hospital_Encounters[Is_Expired] = 1",
            ")",
        ],
    ),
    (
        "In-Hospital Mortality Rate %",
        "Percentage of total inpatient encounters ending in in-hospital expiration.",
        "02. UCI Clinical Quality",
        "0.00%",
        ["DIVIDE([In-Hospital Deaths], [Total Inpatient Encounters], 0)"],
    ),
    (
        "Eligible 30d Readmissions",
        "30-day readmissions occurring among CMS-eligible index discharges.",
        "02. UCI Clinical Quality",
        "#,##0",
        [
            "CALCULATE(",
            "\t[Eligible Index Admissions],",
            "\tFact_Hospital_Encounters[Is_Readmitted_30d_Eligible] = 1",
            ")",
        ],
    ),
    (
        "30-Day Readmission Rate %",
        "CMS-aligned 30-day readmission rate using Eligible Index Admissions in the denominator.",
        "02. UCI Clinical Quality",
        "0.00%",
        ["DIVIDE([Eligible 30d Readmissions], [Eligible Index Admissions], 0)"],
    ),
    (
        "ALOS (Days)",
        "Arithmetic mean inpatient Length of Stay in days.",
        "02. UCI Clinical Quality",
        "#,##0.00",
        ["AVERAGE(Fact_Hospital_Encounters[Time_In_Hospital])"],
    ),
    (
        "GMLOS (Days)",
        "Geometric Mean Length of Stay guarded to Time_In_Hospital > 0 to avoid LN(0) errors.",
        "02. UCI Clinical Quality",
        "#,##0.00",
        [
            "CALCULATE(",
            "\tEXP(",
            "\t\tAVERAGEX(",
            "\t\t\tFact_Hospital_Encounters,",
            "\t\t\tLN(Fact_Hospital_Encounters[Time_In_Hospital])",
            "\t\t)",
            "\t),",
            "\tFact_Hospital_Encounters[Time_In_Hospital] > 0",
            ")",
        ],
    ),
    (
        "First-Encounter 30-Day Readmission Rate %",
        "Patient-level sensitivity check restricted to each patient's earliest encounter.",
        "02. UCI Clinical Quality",
        "0.00%",
        [
            "VAR FirstEligible =",
            "\tCALCULATE(",
            "\t\t[Eligible Index Admissions],",
            "\t\tFact_Hospital_Encounters[Is_First_Patient_Encounter] = 1",
            "\t)",
            "VAR FirstReadmits =",
            "\tCALCULATE(",
            "\t\t[Eligible 30d Readmissions],",
            "\t\tFact_Hospital_Encounters[Is_First_Patient_Encounter] = 1",
            "\t)",
            "RETURN",
            "\tDIVIDE(FirstReadmits, FirstEligible, 0)",
        ],
    ),
]

HOME_MEASURES = {
    "Fact_CMS_HRRP": CMS_MEASURES,
    "Fact_Hospital_Encounters": UCI_MEASURES,
}


def _verify_csv_headers(table: str, cols: list[tuple[str, str, bool, str | None]]) -> None:
    csv_path = CSV_DIR / f"{table}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing star schema CSV: {csv_path}")
    with open(csv_path, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    expected = [c[0] for c in cols]
    if header != expected:
        raise ValueError(f"Header mismatch in {table}.csv: {header} != {expected}")


def build_semantic_model() -> None:
    if SM_DIR.exists():
        shutil.rmtree(SM_DIR)

    def_dir = SM_DIR / "definition"
    tables_dir = def_dir / "tables"

    _write_json(SM_DIR / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {
            "type": "SemanticModel",
            "displayName": REPORT_NAME,
        },
        "config": {
            "version": "2.0",
            "logicalId": _uid("semantic_model"),
        },
    })

    _write_json(SM_DIR / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {
            "qnaEnabled": True,
        },
    })

    _write_text(
        def_dir / "database.tmdl",
        f"database {_uid('database')}\n\tcompatibilityLevel: 1702\n\tcompatibilityMode: powerBI\n\tlanguage: 1033",
    )

    csv_folder_str = str(CSV_DIR.resolve())
    _write_text(
        def_dir / "expressions.tmdl",
        f'expression DataFolder = "{csv_folder_str}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
    )

    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdiscourageImplicitMeasures",
        "",
    ] + [f"ref table {t}" for t in TABLE_SCHEMAS]
    _write_text(def_dir / "model.tmdl", "\n".join(model_lines))

    rel_lines: list[str] = []
    for rel_name, from_tbl, from_col, to_tbl, to_col in RELATIONSHIPS:
        rel_lines.extend([
            f"relationship '{rel_name}'",
            f"\tfromColumn: {from_tbl}.{from_col}",
            f"\ttoColumn: {to_tbl}.{to_col}",
            "",
        ])
    _write_text(def_dir / "relationships.tmdl", "\n".join(rel_lines))

    for tbl, cols in TABLE_SCHEMAS.items():
        _verify_csv_headers(tbl, cols)
        lines = [
            f"/// {TABLE_DESCRIPTIONS[tbl]}",
            f"table {tbl}",
            "",
        ]

        # Measures placed BEFORE columns per tmdl-guidelines.md
        for m_name, m_desc, folder, fmt, dax_lines in HOME_MEASURES.get(tbl, []):
            lines.append(f"\t/// {m_desc}")
            if len(dax_lines) == 1:
                lines.append(f"\tmeasure '{m_name}' = {dax_lines[0]}")
            else:
                lines.append(f"\tmeasure '{m_name}' = ```")
                for dl in dax_lines:
                    lines.append(f"\t\t\t{dl}")
                lines.append("\t\t\t```")
            lines.append(f"\t\tformatString: {fmt}")
            if m_name == "CMS ERR Color Hex":
                lines.append("\t\tisHidden")
            lines.append(f"\t\tdisplayFolder: {folder}")
            lines.append("")

        for col_name, dtype, is_hidden, data_cat in cols:
            lines.append(f"\tcolumn {col_name}")
            lines.append(f"\t\tdataType: {dtype}")
            if is_hidden:
                lines.append("\t\tisHidden")
            if dtype == "int64":
                lines.append("\t\tformatString: 0")
            elif dtype == "decimal":
                lines.append("\t\tformatString: 0.0000")
            if data_cat:
                lines.append(f"\t\tdataCategory: {data_cat}")
            # Keep Sort_Order available in MDX for sortByColumn; disable MDX on hidden FKs
            if is_hidden and col_name != "Sort_Order":
                lines.append("\t\tisAvailableInMdx: false")
            lines.append(f"\t\tsummarizeBy: {'none' if (is_hidden or dtype == 'string') else 'sum'}")
            if (tbl, col_name) in SORT_BY_COLUMN_MAP:
                lines.append(f"\t\tsortByColumn: {SORT_BY_COLUMN_MAP[(tbl, col_name)]}")
            lines.append(f"\t\tsourceColumn: {col_name}")
            lines.append("")

        type_pairs = ", ".join(f'{{"{c}", {PQ_TYPE_MAP[t]}}}' for c, t, _, _ in cols)
        lines.extend([
            f"\tpartition {tbl} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\tlet",
            '\t\t\t\t// Load star schema CSV table from parameterized DataFolder',
            f'\t\t\t\t#"Loaded CSV" = Csv.Document(File.Contents(DataFolder & "\\{tbl}.csv"), [Delimiter=",", Columns={len(cols)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '\t\t\t\t// Promote first row to column headers',
            '\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(#"Loaded CSV", [PromoteAllScalars=true]),',
            '\t\t\t\t// Enforce semantic column data types',
            f'\t\t\t\t#"Changed Types" = Table.TransformColumnTypes(#"Promoted Headers", {{{type_pairs}}})',
            "\t\t\tin",
            '\t\t\t\t#"Changed Types"',
        ])
        _write_text(tables_dir / f"{tbl}.tmdl", "\n".join(lines))


# =============================================================================
# 2. PBIR REPORT BUILDER (powerbi-report-cli scaffold + authoring specs)
# =============================================================================
def _col_proj(entity: str, prop: str, display_name: str | None = None) -> dict:
    proj: dict = {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        proj["displayName"] = display_name
    return proj


def _meas_proj(entity: str, prop: str) -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def _lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def _solid(hex_color: str) -> dict:
    return {"solid": {"color": _lit(f"'{hex_color}'")}}


VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"


def _textbox(vid: str, x: int, y: int, w: int, h: int, z: int, title_text: str, subtitle_text: str) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [{
                                    "value": title_text,
                                    "textStyle": {
                                        "fontFamily": "Segoe UI Semibold",
                                        "fontSize": "22px",
                                        "color": "#0F172A",
                                    },
                                }],
                                "horizontalTextAlignment": "left",
                            },
                            {
                                "textRuns": [{
                                    "value": subtitle_text,
                                    "textStyle": {
                                        "fontFamily": "Segoe UI",
                                        "fontSize": "12px",
                                        "color": "#475569",
                                    },
                                }],
                                "horizontalTextAlignment": "left",
                            },
                        ]
                    }
                }]
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "padding": [{
                    "properties": {
                        "top": _lit("0D"), "bottom": _lit("0D"),
                        "left": _lit("0D"), "right": _lit("0D"),
                    }
                }],
            },
        },
    }


def _slicer(vid: str, x: int, y: int, w: int, h: int, z: int, entity: str, prop: str, header_text: str) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {"projections": [_col_proj(entity, prop)]}
                }
            },
            "objects": {
                "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
                "header": [{"properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{header_text}'"),
                }}],
            },
            "visualContainerObjects": {
                "padding": [{
                    "properties": {
                        "top": _lit("8D"), "bottom": _lit("8D"),
                        "left": _lit("8D"), "right": _lit("8D"),
                    }
                }],
            },
        },
    }


def _card_strip(vid: str, x: int, y: int, w: int, h: int, z: int, entity: str, measures: list[str]) -> dict:
    # Multi-value cardVisual (role = "Data") sized per card-part-02.md for 1080p (h=97, 28D/14D)
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "cardVisual",
            "query": {
                "queryState": {
                    "Data": {"projections": [_meas_proj(entity, m) for m in measures]}
                }
            },
            "objects": {
                "value": [{
                    "properties": {
                        "fontSize": _lit("28D"),
                        "labelDisplayUnits": _lit("1D"),
                    },
                    "selector": {"id": "default"},
                }],
                "label": [{"properties": {"fontSize": _lit("14D")}, "selector": {"id": "default"}}],
                "padding": [{"properties": {"paddingUniform": _lit("8D")}, "selector": {"id": "default"}}],
                "layout": [{"properties": {"paddingUniform": _lit("0D")}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": {
                "padding": [{
                    "properties": {
                        "top": _lit("8D"), "bottom": _lit("8D"),
                        "left": _lit("8D"), "right": _lit("8D"),
                    },
                    "selector": {"id": "default"},
                }],
                "spacing": [{
                    "properties": {
                        "customizeSpacing": _lit("true"),
                        "verticalSpacing": _lit("2D"),
                    },
                    "selector": {"id": "default"},
                }],
            },
        },
    }


def _clustered_bar(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    cat_entity: str,
    cat_prop: str,
    y_entity: str,
    y_meas: str,
    title: str,
    tooltips: list[tuple[str, str]] | None = None,
    sort_by: tuple[str, str, str] | None = None,  # (kind: Measure|Column, entity, prop)
    sort_dir: str = "Descending",
    bar_color: str = "#1B6CA8",
    ref_line_50: bool = False,
) -> dict:
    query_state: dict = {
        "Category": {"projections": [_col_proj(cat_entity, cat_prop)]},
        "Y": {"projections": [_meas_proj(y_entity, y_meas)]},
    }
    if tooltips:
        query_state["Tooltips"] = {"projections": [_meas_proj(te, tm) for te, tm in tooltips]}

    query: dict = {"queryState": query_state}
    if sort_by:
        skind, sentity, sprop = sort_by
        field_expr = (
            {"Measure": {"Expression": {"SourceRef": {"Entity": sentity}}, "Property": sprop}}
            if skind == "Measure"
            else {"Column": {"Expression": {"SourceRef": {"Entity": sentity}}, "Property": sprop}}
        )
        query["sortDefinition"] = {
            "sort": [{"field": field_expr, "direction": sort_dir}],
            "isDefaultSort": True,
        }

    vco: dict = {
        "title": [{
            "properties": {
                "show": _lit("true"),
                "text": _lit(f"'{title}'"),
            }
        }],
        "subTitle": [{"properties": {"show": _lit("false")}}],
    }
    if tooltips:
        vco["visualTooltip"] = [{"properties": {"show": _lit("true")}}]

    objects: dict = {
        "dataPoint": [{"properties": {"defaultColor": _solid(bar_color)}}],
        "valueAxis": [{"properties": {"start": _lit("0D"), "show": _lit("true")}}],
        "labels": [{"properties": {"show": _lit("true")}}],
    }
    if ref_line_50:
        objects["xAxisReferenceLine"] = [{
            "properties": {
                "show": _lit("true"),
                "displayName": _lit("'50% Parity'"),
                "value": _lit("0.5D"),
                "style": _lit("'dashed'"),
                "lineColor": _solid("#64748B"),
                "position": _lit("'front'"),
                "dataLabelShow": _lit("true"),
                "dataLabelText": _lit("'Name'"),
                "dataLabelColor": _solid("#475569"),
            },
            "selector": {"id": "parity50"},
        }]

    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "clusteredBarChart",
            "query": query,
            "objects": objects,
            "visualContainerObjects": vco,
        },
    }


def _pivot_table(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    row_entity: str,
    row_prop: str,
    row_label: str,
    val_entity: str,
    measures: list[str],
    title: str,
    sort_measure: str,
    cf_color_measure: tuple[str, str, str] | None = None,  # (target_meas, color_ent, color_meas)
) -> dict:
    objects: dict = {
        "columnHeaders": [{
            "properties": {
                "columnAdjustment": _lit("'growToFit'"),
                "autoSizeColumnWidth": _lit("true"),
            }
        }]
    }
    if cf_color_measure:
        t_meas, c_ent, c_meas = cf_color_measure
        objects["values"] = [{
            "properties": {
                "fontColor": {
                    "solid": {
                        "color": {
                            "expr": {
                                "Measure": {
                                    "Expression": {"SourceRef": {"Entity": c_ent}},
                                    "Property": c_meas,
                                }
                            }
                        }
                    }
                }
            },
            "selector": {
                "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                "metadata": f"{val_entity}.{t_meas}",
            },
        }]

    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "pivotTable",
            "query": {
                "queryState": {
                    "Rows": {"projections": [_col_proj(row_entity, row_prop, row_label)]},
                    "Values": {"projections": [_meas_proj(val_entity, m) for m in measures]},
                },
                "sortDefinition": {
                    "sort": [{
                        "field": {
                            "Measure": {
                                "Expression": {"SourceRef": {"Entity": val_entity}},
                                "Property": sort_measure,
                            }
                        },
                        "direction": "Descending",
                    }],
                    "isDefaultSort": True,
                },
            },
            "objects": objects,
            "visualContainerObjects": {
                "title": [{
                    "properties": {
                        "show": _lit("true"),
                        "text": _lit(f"'{title}'"),
                    }
                }]
            },
        },
    }


def _table_ex(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    columns: list[tuple[str, str, str]],
    title: str,
    sort_col: tuple[str, str, str] | None = None,
    filters: list[dict] | None = None,
) -> dict:
    query: dict = {
        "queryState": {
            "Values": {"projections": [_col_proj(ent, col, lbl) for ent, col, lbl in columns]}
        }
    }
    if sort_col:
        s_ent, s_col, s_dir = sort_col
        query["sortDefinition"] = {
            "sort": [{
                "field": {"Column": {"Expression": {"SourceRef": {"Entity": s_ent}}, "Property": s_col}},
                "direction": s_dir,
            }],
            "isDefaultSort": True,
        }

    container: dict = {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": query,
            "objects": {
                "columnHeaders": [{
                    "properties": {
                        "columnAdjustment": _lit("'growToFit'"),
                        "autoSizeColumnWidth": _lit("true"),
                    }
                }]
            },
            "visualContainerObjects": {
                "title": [{
                    "properties": {
                        "show": _lit("true"),
                        "text": _lit(f"'{title}'"),
                    }
                }]
            },
        },
    }
    if filters:
        container["filterConfig"] = {"filters": filters}
    return container


def _back_button(vid: str, x: int, y: int, w: int, h: int, z: int) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "actionButton",
            "objects": {
                "text": [
                    {"properties": {"show": _lit("true")}},
                    {
                        "properties": {
                            "text": _lit("'Back to Clinical Quality'"),
                            "fontSize": _lit("12D"),
                            "fontColor": _solid("#FFFFFF"),
                            "horizontalAlignment": _lit("'center'"),
                        },
                        "selector": {"id": "default"},
                    },
                ],
                "icon": [{"properties": {"show": _lit("false")}}],
                "fill": [
                    {"properties": {"show": _lit("true")}},
                    {"properties": {"fillColor": _solid("#1B6CA8")}, "selector": {"id": "default"}},
                    {"properties": {"fillColor": _solid("#0F4C81")}, "selector": {"id": "hover"}},
                ],
                "outline": [{"properties": {"show": _lit("false")}}],
                "shape": [
                    {"properties": {"tileShape": _lit("'rectangleRounded'"), "roundEdge": _lit("8L")}},
                    {"properties": {"tileShape": _lit("'rectangleRounded'")}, "selector": {"id": "default"}},
                ],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "visualLink": [{"properties": {"show": _lit("true"), "type": _lit("'Back'")}}],
            },
            "drillFilterOtherVisuals": True,
        },
        "howCreated": "InsertVisualButton",
    }


def _install_custom_theme() -> None:
    base_theme = json.loads(BASE_THEME_ASSET.read_text(encoding="utf-8"))
    base_theme["name"] = THEME_FILENAME
    base_theme["dataColors"] = [
        "#1B6CA8", "#D95F02", "#0F766E", "#D97706", "#64748B", "#0284C7", "#475569", "#7C3AED"
    ]
    base_theme["good"] = "#1B6CA8"
    base_theme["neutral"] = "#D97706"
    base_theme["bad"] = "#D95F02"
    base_theme["maximum"] = "#D95F02"
    base_theme["center"] = "#D97706"
    base_theme["minimum"] = "#1B6CA8"
    base_theme["background"] = "#F8FAFC"
    base_theme["foreground"] = "#0F172A"
    base_theme["tableAccent"] = "#1B6CA8"
    if "cardVisual" in base_theme.get("visualStyles", {}) and "*" in base_theme["visualStyles"]["cardVisual"]:
        for bad_key in ("border", "spacing", "padding"):
            base_theme["visualStyles"]["cardVisual"]["*"].pop(bad_key, None)

    theme_dst = RPT_DIR / "StaticResources" / "RegisteredResources" / THEME_FILENAME
    _write_json(theme_dst, base_theme)

    report_json_path = RPT_DIR / "definition" / "report.json"
    rj = json.loads(report_json_path.read_text(encoding="utf-8"))
    rj["themeCollection"]["customTheme"] = {
        "name": THEME_FILENAME,
        "reportVersionAtImport": {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"},
        "type": "RegisteredResources",
    }
    rj["resourcePackages"] = [
        pkg for pkg in rj.get("resourcePackages", []) if pkg.get("name") != "RegisteredResources"
    ]
    rj["resourcePackages"].append({
        "name": "RegisteredResources",
        "type": "RegisteredResources",
        "items": [{
            "name": THEME_FILENAME,
            "path": THEME_FILENAME,
            "type": "CustomTheme",
        }],
    })
    _write_json(report_json_path, rj)


def _write_page(page_id: str, display_name: str, visuals: list[dict], extra: dict | None = None) -> None:
    pdir = RPT_DIR / "definition" / "pages" / page_id
    page_obj: dict = {
        "$schema": PAGE_SCHEMA,
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 1080,
        "width": 1920,
        "objects": {
            "background": [{
                "properties": {
                    "color": _solid("#F8FAFC"),
                    "transparency": _lit("0D"),
                }
            }]
        },
    }
    if extra:
        page_obj.update(extra)
    _write_json(pdir / "page.json", page_obj)
    for vis in visuals:
        _write_json(pdir / "visuals" / vis["name"] / "visual.json", vis)


def build_report_with_cli() -> None:
    if RPT_DIR.exists():
        shutil.rmtree(RPT_DIR)
    if PBIP_FILE.exists():
        PBIP_FILE.unlink()

    # 1. Scaffold official PBIP shell offline using Microsoft CLI
    res = subprocess.run(
        [
            CLI_CMD, "scaffold", str(HERE),
            "--name", REPORT_NAME,
            "--model-path", f"../{REPORT_NAME}.SemanticModel",
            "--page-name", "Executive CMS HRRP Scorecard",
            "--force", "--offline",
        ],
        capture_output=True, text=True, check=True,
    )
    scaffold_meta = json.loads(res.stdout)
    p1_id = scaffold_meta["data"]["pageId"]
    p2_id = "ReportSection" + _hex("page2_uci_clinical", 24)
    p3_id = "ReportSection" + _hex("page3_cohort_drill", 24)

    # 2. Register cache-busted custom theme adapted from official base.json
    _install_custom_theme()

    # 3. Update pages.json with all 3 page IDs
    pages_json_path = RPT_DIR / "definition" / "pages" / "pages.json"
    pj = json.loads(pages_json_path.read_text(encoding="utf-8"))
    pj["pageOrder"] = [p1_id, p2_id, p3_id]
    pj["activePageName"] = p1_id
    _write_json(pages_json_path, pj)

    # 4. Author Page 1: Executive CMS HRRP Scorecard (1920 x 1080)
    p1_visuals = [
        _textbox(
            _hex("p1.title"), 24, 20, 1400, 68, 1000,
            "CMS FY 2026 HRRP: 48.15% of Scored US Hospital Pairs Face Penalties",
            "3,055 US Medicare Hospitals across 51 Jurisdictions (07/2021-06/2024) | Primary ERR = Median across all 11,720 scored pairs",
        ),
        _slicer(
            _hex("p1.slicer"), 1444, 16, 452, 80, 2000,
            "Dim_CMS_Condition", "Condition_Short_Name", "CMS HRRP Condition",
        ),
        _card_strip(
            _hex("p1.kpis"), 24, 108, 1872, 97, 3000,
            "Fact_CMS_HRRP",
            [
                "CMS Total Hospitals",
                "CMS Scored Pairs",
                "CMS Penalized Pairs (ERR > 1.0)",
                "CMS Penalized Pair Rate %",
                "CMS Median ERR",
            ],
        ),
        _clustered_bar(
            _hex("p1.cond_bar"), 24, 225, 1080, 831, 4000,
            "Dim_CMS_Condition", "Condition_Short_Name",
            "Fact_CMS_HRRP", "CMS Penalized Pair Rate %",
            "CMS Penalized Pair Rate % by Condition (Hover for Median ERR & Coverage)",
            tooltips=[
                ("Fact_CMS_HRRP", "CMS Median ERR"),
                ("Fact_CMS_HRRP", "CMS Scored Hospital Coverage %"),
                ("Fact_CMS_HRRP", "CMS Uncensored Discharge-Weighted ERR"),
            ],
            sort_by=("Measure", "Fact_CMS_HRRP", "CMS Penalized Pair Rate %"),
            sort_dir="Descending",
            bar_color="#1B6CA8",
            ref_line_50=True,
        ),
        _pivot_table(
            _hex("p1.state_tbl"), 1124, 225, 772, 831, 5000,
            "Dim_Facility", "State", "State",
            "Fact_CMS_HRRP",
            [
                "CMS Total Hospitals",
                "CMS Scored Pairs",
                "CMS Penalized Pair Rate %",
                "CMS Median ERR",
            ],
            "US Jurisdictions Ranked by CMS HRRP Penalty Exposure",
            sort_measure="CMS Penalized Pair Rate %",
            cf_color_measure=("CMS Median ERR", "Fact_CMS_HRRP", "CMS ERR Color Hex"),
        ),
    ]
    _write_page(p1_id, "Executive CMS HRRP Scorecard", p1_visuals)

    # 5. Author Page 2: Clinical Quality & Readmissions (1920 x 1080)
    p2_visuals = [
        _textbox(
            _hex("p2.title"), 24, 20, 1400, 68, 1000,
            "UCI 130-US Hospitals: Eligible 30-Day Readmission Rate Is 11.29%",
            "101,766 Inpatient Encounters (71,518 Patients) | ALOS 4.40 d vs GMLOS 3.47 d | Excludes 4,551 Expired/Hospice/Transfer Stays",
        ),
        _slicer(
            _hex("p2.slicer"), 1444, 16, 452, 80, 2000,
            "Dim_Discharge_Disposition", "Exclusion_Category", "Denominator Eligibility",
        ),
        _card_strip(
            _hex("p2.kpis"), 24, 108, 1872, 97, 3000,
            "Fact_Hospital_Encounters",
            [
                "Total Inpatient Encounters",
                "Eligible Index Admissions",
                "30-Day Readmission Rate %",
                "ALOS (Days)",
                "GMLOS (Days)",
            ],
        ),
        _clustered_bar(
            _hex("p2.a1c_bar"), 24, 225, 926, 405, 4000,
            "Dim_A1C_Stage", "A1C_Stage_Label",
            "Fact_Hospital_Encounters", "30-Day Readmission Rate %",
            "30-Day Readmission Rate % by HbA1c Stage (Sort Order 1-4)",
            tooltips=[("Fact_Hospital_Encounters", "Eligible Index Admissions"), ("Fact_Hospital_Encounters", "ALOS (Days)")],
            sort_by=("Column", "Dim_A1C_Stage", "A1C_Stage_Label"),
            sort_dir="Ascending",
            bar_color="#D95F02",
        ),
        _clustered_bar(
            _hex("p2.glu_bar"), 24, 650, 453, 406, 5000,
            "Dim_Glucose_Stage", "Glucose_Stage_Label",
            "Fact_Hospital_Encounters", "30-Day Readmission Rate %",
            "Readmission % by Glucose Stage (1-4)",
            tooltips=[("Fact_Hospital_Encounters", "Eligible Index Admissions")],
            sort_by=("Column", "Dim_Glucose_Stage", "Glucose_Stage_Label"),
            sort_dir="Ascending",
            bar_color="#0F766E",
        ),
        _clustered_bar(
            _hex("p2.age_bar"), 497, 650, 453, 406, 6000,
            "Dim_Age_Bracket", "Age_Bracket",
            "Fact_Hospital_Encounters", "30-Day Readmission Rate %",
            "Readmission % by Age Bracket (1-10)",
            tooltips=[("Fact_Hospital_Encounters", "Eligible Index Admissions")],
            sort_by=("Column", "Dim_Age_Bracket", "Age_Bracket"),
            sort_dir="Ascending",
            bar_color="#1B6CA8",
        ),
        _pivot_table(
            _hex("p2.diag_tbl"), 970, 225, 926, 831, 7000,
            "Dim_Primary_Diagnosis", "Primary_Diagnosis_Group", "Primary Diagnosis Group",
            "Fact_Hospital_Encounters",
            [
                "Eligible Index Admissions",
                "Eligible 30d Readmissions",
                "30-Day Readmission Rate %",
                "ALOS (Days)",
                "GMLOS (Days)",
            ],
            "Primary Diagnosis Drivers (Right-Click Row -> Drill Through)",
            sort_measure="30-Day Readmission Rate %",
        ),
    ]
    _write_page(p2_id, "Clinical Quality & Readmissions", p2_visuals)

    # 6. Author Page 3: Patient Cohort Drill-Through (1920 x 1080, Keep all filters = On)
    dt_fields = [
        ("Dim_Primary_Diagnosis", "Primary_Diagnosis_Group"),
        ("Dim_Age_Bracket", "Age_Bracket"),
        ("Dim_A1C_Stage", "A1C_Stage_Label"),
    ]
    dt_filters = []
    dt_params = []
    for ent, prop in dt_fields:
        fid = "Filter" + _hex(f"dt.{ent}.{prop}", 24)
        col_expr = {"Column": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}
        dt_filters.append({
            "name": fid,
            "field": col_expr,
            "type": "Categorical",
            "howCreated": "Drillthrough",
        })
        dt_params.append({
            "name": f"Param_{fid}",
            "boundFilter": fid,
            "fieldExpr": col_expr,
        })

    p3_extra = {
        "filterConfig": {"filters": dt_filters},
        "pageBinding": {
            "name": "Pod",
            "type": "Drillthrough",
            "parameters": dt_params,
        },
    }
    p3_visuals = [
        _textbox(
            _hex("p3.title"), 24, 20, 1580, 68, 1000,
            "Patient Cohort Drill-Through — 72-Hour Post-Discharge Outreach Queue",
            "Keep all filters = On | Inherited Diagnosis, Age & HbA1c cohort slice for Care Management Nurses",
        ),
        _back_button(_hex("p3.back_btn"), 1636, 24, 260, 48, 2000),
        _card_strip(
            _hex("p3.kpis"), 24, 108, 1872, 97, 3000,
            "Fact_Hospital_Encounters",
            [
                "Eligible Index Admissions",
                "30-Day Readmission Rate %",
                "ALOS (Days)",
                "GMLOS (Days)",
            ],
        ),
        _table_ex(
            _hex("p3.enc_tbl"), 24, 225, 1872, 831, 4000,
            [
                ("Fact_Hospital_Encounters", "Encounter_ID", "Encounter ID"),
                ("Fact_Hospital_Encounters", "Patient_Nbr", "Patient Nbr"),
                ("Dim_Age_Bracket", "Age_Bracket", "Age"),
                ("Dim_Primary_Diagnosis", "Primary_Diagnosis_Group", "Primary Diagnosis"),
                ("Fact_Hospital_Encounters", "Primary_ICD9_Raw", "ICD-9"),
                ("Dim_A1C_Stage", "A1C_Stage_Label", "HbA1c"),
                ("Dim_Glucose_Stage", "Glucose_Stage_Label", "Glucose"),
                ("Fact_Hospital_Encounters", "Time_In_Hospital", "LOS (Days)"),
                ("Fact_Hospital_Encounters", "Num_Medications", "Meds"),
                ("Dim_Discharge_Disposition", "Discharge_Disposition_Desc", "Discharge Disposition"),
                ("Fact_Hospital_Encounters", "Is_Readmitted_30d_Eligible", "30d Readmit"),
            ],
            "Actionable Patient Encounter Queue (Eligible Index Discharges, Readmitted First)",
            sort_col=("Fact_Hospital_Encounters", "Is_Readmitted_30d_Eligible", "Descending"),
            filters=[{
                "name": "Filter" + _hex("p3.elig_only", 24),
                "field": {
                    "Column": {
                        "Expression": {"SourceRef": {"Entity": "Fact_Hospital_Encounters"}},
                        "Property": "Is_Eligible_Index",
                    }
                },
                "type": "Categorical",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "f", "Entity": "Fact_Hospital_Encounters", "Type": 0}],
                    "Where": [{
                        "Condition": {
                            "In": {
                                "Expressions": [{
                                    "Column": {
                                        "Expression": {"SourceRef": {"Source": "f"}},
                                        "Property": "Is_Eligible_Index",
                                    }
                                }],
                                "Values": [[_lit("1L")["expr"]]],
                            }
                        }
                    }],
                },
                "howCreated": "User",
            }],
        ),
    ]
    _write_page(p3_id, "Patient Cohort Drill-Through", p3_visuals, extra=p3_extra)

    # 7. Validate PBIR with Microsoft powerbi-report-author CLI
    val_res = subprocess.run(
        [CLI_CMD, "validate", str(RPT_DIR)],
        capture_output=True, text=True, check=True,
    )
    print(val_res.stdout.strip())


def build_all() -> None:
    build_semantic_model()
    build_report_with_cli()
    print(f"PBIP Built & Validated: {PBIP_FILE}")


if __name__ == "__main__":
    build_all()
