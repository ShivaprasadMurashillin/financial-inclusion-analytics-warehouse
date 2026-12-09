from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "Financial_Inclusion_Analytics_Project.zip"
ROOT_FILES = ["README.md", "Project_Summary.docx", "requirements.txt", "seed_manifest.json"]
SRC_FILES = ["generate_data.py", "profile_raw.py", "compare_seeded_issues.py", "run_pipeline.py", "hand_check.py", "validate_kpis.py", "export_test_results.py", "render_schema_diagram.py"]
DOC_FILES = [
    "project_summary.md", "dashboard_validation.md", "data_dictionary.md",
    "data_profiling_report.md", "hand_check.md", "kpi_definitions.md",
    "kpi_validation.md", "schema_diagram.mmd", "schema_diagram.png",
    "seeded_issues.md", "test_report.md",
]
SCREENSHOTS = [
    "01_portfolio_health.png", "02_collection_efficiency_state.png",
    "03_collection_efficiency_branch.png", "04_repayment_vintage.png",
    "05_digital_collections.png", "06_missing_feed_warning.png", "07_filter_example.png",
]
OUTPUTS = ["profiling_summary.csv", "profiling_findings.csv", "seed_comparison.csv", "dpd_discrepancies.csv", "test_results.csv", "test_results.json", "test_results.xml"]

with ZipFile(ARCHIVE, "w", ZIP_DEFLATED, compresslevel=6) as z:
    for name in ROOT_FILES:
        z.write(ROOT / name, name)
    for name in SRC_FILES:
        z.write(ROOT / "src" / name, Path("src") / name)
    for folder, suffix in [("sql", ".sql"), ("tests", ".py"), ("dashboard", ".py")]:
        for path in sorted((ROOT / folder).glob(f"*{suffix}")):
            if path.is_file():
                z.write(path, path.relative_to(ROOT))
    for name in DOC_FILES:
        z.write(ROOT / "docs" / name, Path("docs") / name)
    for name in SCREENSHOTS:
        z.write(ROOT / "screenshots" / name, Path("screenshots") / name)
    for name in OUTPUTS:
        z.write(ROOT / "outputs" / name, Path("outputs") / name)

with ZipFile(ARCHIVE) as z:
    bad = z.testzip()
    names = z.namelist()
    required = [*ROOT_FILES, *(f"docs/{x}" for x in DOC_FILES), *(f"screenshots/{x}" for x in SCREENSHOTS), "dashboard/app.py", "tests/test_warehouse.py", "sql/warehouse.sql"]
    missing = [x for x in required if x not in names]
    forbidden = [x for x in names if "IMPLEMENTATION_PLAN.md" in x or x.startswith("data/raw/") or x.endswith((".sqlite", ".db")) or "extra_captures/" in x]
    if bad or missing or forbidden:
        raise SystemExit(f"ZIP verification failed: bad={bad}, missing={missing}, forbidden={forbidden}")
print(f"Created {ARCHIVE.name}: {ARCHIVE.stat().st_size:,} bytes; {len(names)} files; ZIP integrity passed.")
