"""
test_pbip_integrity.py — Automated Verification for Official Dual-Skill PBIP Build
Verifies semantic-model-authoring TMDL compliance + powerbi-report-cli PBIR compliance.

Run:  python -m pytest test_pbip_integrity.py -v
"""
import json
import re
from pathlib import Path

PROJECT = Path(__file__).parent
PBI_DIR = PROJECT / "powerbi"
PBIP_FILE = PBI_DIR / "Hospital_VBC_Readmissions_360.pbip"
SM_DIR = PBI_DIR / "Hospital_VBC_Readmissions_360.SemanticModel"
RPT_DIR = PBI_DIR / "Hospital_VBC_Readmissions_360.Report"
SPEC_BRIEF = PROJECT / "_brief" / "report-spec.md"

EXPECTED_TABLES = [
    "Dim_Facility", "Dim_CMS_Condition", "Fact_CMS_HRRP",
    "Dim_Admission_Type", "Dim_Discharge_Disposition", "Dim_Admission_Source",
    "Dim_Primary_Diagnosis", "Dim_A1C_Stage", "Dim_Glucose_Stage",
    "Dim_Age_Bracket", "Fact_Hospital_Encounters",
]


class TestReportSpecBrief:
    def test_brief_exists_with_canonical_design_brief(self):
        assert SPEC_BRIEF.exists()
        txt = SPEC_BRIEF.read_text(encoding="utf-8")
        assert "generated_by: powerbi-report-cli" in txt
        assert "contract_version: 1" in txt
        assert "space_audit:" in txt


class TestTMDLSemanticModelCompliance:
    def test_official_tmdl_files_exist_with_tab_indentation_and_no_bloat(self):
        def_dir = SM_DIR / "definition"
        tmdl_files = [
            def_dir / "database.tmdl",
            def_dir / "expressions.tmdl",
            def_dir / "model.tmdl",
            def_dir / "relationships.tmdl",
            *[def_dir / "tables" / f"{t}.tmdl" for t in EXPECTED_TABLES],
        ]
        assert not (def_dir / "tables" / "_Measures.tmdl").exists(), (
            "Measures must be hosted on home Fact tables per modeling-guidelines.md, not _Measures."
        )
        for tf in tmdl_files:
            assert tf.exists(), f"Missing TMDL file: {tf}"
            txt = tf.read_text(encoding="utf-8")
            assert "lineageTag:" not in txt, f"Manual lineageTag found in {tf.name}."
            assert "annotation PBI_" not in txt, f"Manual PBI_* annotation found in {tf.name}."
            for i, line in enumerate(txt.splitlines(), start=1):
                if line.strip() and line.startswith(" "):
                    raise AssertionError(f"{tf.name}:{i} uses leading spaces instead of tabs.")

    def test_database_and_expressions_and_model_properties(self):
        def_dir = SM_DIR / "definition"
        db_txt = (def_dir / "database.tmdl").read_text(encoding="utf-8")
        assert re.match(r"^database\s+[0-9a-f\-]{36}", db_txt)
        assert "\tcompatibilityLevel: 1702" in db_txt

        expr_txt = (def_dir / "expressions.tmdl").read_text(encoding="utf-8")
        m = re.search(r'expression DataFolder = "([^"]+)"', expr_txt)
        assert m and m.group(1).replace("\\", "/").endswith("star_schema/csv"), (
            "DataFolder M parameter must point to star_schema/csv."
        )
        assert (PROJECT / "star_schema" / "csv").is_dir(), (
            "Generated star_schema/csv directory must exist (run etl/build_star_schema.py)."
        )

        model_txt = (def_dir / "model.tmdl").read_text(encoding="utf-8")
        assert "\tdiscourageImplicitMeasures" in model_txt
        assert "\tdefaultPowerBIDataSourceVersion: powerBI_V3" in model_txt

    def test_decimal_types_hidden_fks_data_category_and_sort_by_column(self):
        tables_dir = SM_DIR / "definition" / "tables"
        cms_txt = (tables_dir / "Fact_CMS_HRRP.tmdl").read_text(encoding="utf-8")
        assert "dataType: double" not in cms_txt, "Use decimal instead of double per modeling-guidelines.md."
        assert "dataType: decimal" in cms_txt
        assert "\t\tisHidden" in cms_txt

        fac_txt = (tables_dir / "Dim_Facility.tmdl").read_text(encoding="utf-8")
        assert "\t\tdataCategory: StateOrProvince" in fac_txt

        for dim in ("Dim_A1C_Stage", "Dim_Glucose_Stage", "Dim_Age_Bracket"):
            txt = (tables_dir / f"{dim}.tmdl").read_text(encoding="utf-8")
            assert "\t\tsortByColumn: Sort_Order" in txt

    def test_18_measures_hosted_on_fact_tables_before_columns(self):
        tables_dir = SM_DIR / "definition" / "tables"
        cms_txt = (tables_dir / "Fact_CMS_HRRP.tmdl").read_text(encoding="utf-8")
        uci_txt = (tables_dir / "Fact_Hospital_Encounters.tmdl").read_text(encoding="utf-8")

        cms_m = re.findall(r"^\tmeasure\s+'([^']+)'\s*=", cms_txt, flags=re.M)
        uci_m = re.findall(r"^\tmeasure\s+'([^']+)'\s*=", uci_txt, flags=re.M)
        assert len(cms_m) == 9
        assert len(uci_m) == 10
        assert "CMS ERR Color Hex" in cms_m
        assert cms_txt.index("\tmeasure ") < cms_txt.index("\tcolumn ")
        assert uci_txt.index("\tmeasure ") < uci_txt.index("\tcolumn ")

        compact_uci = re.sub(r"\s+", "", uci_txt).upper()
        assert "TIME_IN_HOSPITAL]>0" in compact_uci

    def test_9_named_single_direction_relationships_decoupled(self):
        rel_txt = (SM_DIR / "definition" / "relationships.tmdl").read_text(encoding="utf-8")
        rels = re.findall(r"^relationship\s+'[^']+'", rel_txt, flags=re.M)
        assert len(rels) == 9
        assert "bothDirections" not in rel_txt
        cms_tables = {"Fact_CMS_HRRP", "Dim_Facility", "Dim_CMS_Condition"}
        uci_tables = set(EXPECTED_TABLES) - cms_tables
        for src, dst in re.findall(r"fromColumn:\s*(\w+)\.\w+\s*\n\ttoColumn:\s*(\w+)\.\w+", rel_txt):
            assert not ((src in cms_tables and dst in uci_tables) or (src in uci_tables and dst in cms_tables))


class TestPBIRReportCompliance:
    def test_pbip_and_theme_registration(self):
        pbip = json.loads(PBIP_FILE.read_text(encoding="utf-8"))
        assert pbip["artifacts"][0]["report"]["path"] == "Hospital_VBC_Readmissions_360.Report"
        rj = json.loads((RPT_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
        theme_name = rj["themeCollection"]["customTheme"]["name"]
        assert theme_name.endswith(".json")
        theme_file = RPT_DIR / "StaticResources" / "RegisteredResources" / theme_name
        assert theme_file.exists()
        theme_obj = json.loads(theme_file.read_text(encoding="utf-8"))
        assert theme_obj["name"] == theme_name

    def test_three_1920x1080_pages_visual_types_and_drillthrough(self):
        pages_dir = RPT_DIR / "definition" / "pages"
        pages_meta = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
        assert len(pages_meta["pageOrder"]) == 3

        all_types: list[str] = []
        for idx, pid in enumerate(pages_meta["pageOrder"], start=1):
            pjson = json.loads((pages_dir / pid / "page.json").read_text(encoding="utf-8"))
            assert pjson["width"] == 1920 and pjson["height"] == 1080
            vis_files = list((pages_dir / pid / "visuals").glob("*/visual.json"))
            page_types = []
            for vf in vis_files:
                v = json.loads(vf.read_text(encoding="utf-8"))
                vt = v["visual"]["visualType"]
                page_types.append(vt)
                all_types.append(vt)
                if vt == "cardVisual":
                    assert "Data" in v["visual"]["query"]["queryState"]
                    assert v["visual"]["objects"]["value"][0]["properties"]["labelDisplayUnits"]["expr"]["Literal"]["Value"] == "1D"
                if vt == "clusteredBarChart":
                    assert v["visual"]["visualContainerObjects"]["subTitle"][0]["properties"]["show"]["expr"]["Literal"]["Value"] == "false"
                if vt == "textbox":
                    assert isinstance(v["visual"]["objects"]["general"][0]["properties"]["paragraphs"], list)
            assert "textbox" in page_types
            assert "cardVisual" in page_types
            if idx in (1, 2):
                assert "pivotTable" in page_types
            if idx == 3:
                assert pjson["pageBinding"]["type"] == "Drillthrough"
                assert len(pjson["pageBinding"]["parameters"]) == 3
                assert all(f.get("howCreated") == "Drillthrough" for f in pjson["filterConfig"]["filters"])
                assert "actionButton" in page_types
                assert "tableEx" in page_types
        assert "card" not in all_types and "multiRowCard" not in all_types
