import os
import csv
import subprocess
import sys
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))

def test_ingestion_script():
    script_path = os.path.join(REPO_ROOT, "src", "ingestion.py")
    res = subprocess.run([sys.executable, script_path], cwd=REPO_ROOT, capture_output=True, text=True)
    assert res.returncode == 0, f"Ingestion failed with error: {res.stderr}"
    assert "Ingestion complete" in res.stdout

def test_transformation_script():
    script_path = os.path.join(REPO_ROOT, "src", "transformation_star_schema.py")
    res = subprocess.run([sys.executable, script_path], cwd=REPO_ROOT, capture_output=True, text=True)
    assert res.returncode == 0, f"Transformation failed with error: {res.stderr}"
    assert "Star schema complete" in res.stdout

def test_output_csv_files_exist():
    fact_csv = os.path.join(REPO_ROOT, "data", "processed", "fact_emissions.csv")
    dim_csv = os.path.join(REPO_ROOT, "data", "processed", "dim_producer.csv")
    assert os.path.exists(fact_csv), "fact_emissions.csv should exist"
    assert os.path.exists(dim_csv), "dim_producer.csv should exist"
    assert os.path.getsize(fact_csv) > 0
    assert os.path.getsize(dim_csv) > 0


def _rows(*parts):
    with open(os.path.join(REPO_ROOT, *parts), newline="") as f:
        return list(csv.DictReader(f))


def test_verification_rules_split_every_record():
    raw = _rows("data", "raw", "usda_nass_livestock.csv")
    clean = _rows("data", "processed", "clean_usda.csv")
    quarantined = _rows("data", "quarantine", "quarantined_usda.csv")
    assert len(clean) + len(quarantined) == len(raw)
    assert all(r["region"] and int(r["head_count"]) > 0 for r in clean)
    assert all(r["quarantine_reason"] for r in quarantined)


def test_every_fact_has_a_factor_and_a_producer():
    facts = _rows("data", "processed", "fact_emissions.csv")
    producers = {r["producer_id"] for r in _rows("data", "processed", "dim_producer.csv")}
    assert all(float(r["emissions_factor"]) > 0 for r in facts)
    assert {r["producer_id"] for r in facts} <= producers
    for r in facts[:50]:
        expected = round(int(r["head_count"]) * float(r["emissions_factor"]), 2)
        assert abs(float(r["total_emissions_mt_co2e"]) - expected) < 0.01


sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from ingestion import verify_row  # noqa: E402

GOOD = {"region": "Midwest", "head_count": "120"}


@pytest.mark.parametrize("row, expected", [
    (GOOD, []),
    ({**GOOD, "region": ""}, ["Missing Critical Data Element: Region"]),
    ({**GOOD, "region": "   "}, ["Missing Critical Data Element: Region"]),
    ({**GOOD, "head_count": "0"}, ["Invalid Integrity Check: Negative/Zero Head Count"]),
    ({**GOOD, "head_count": "-5"}, ["Invalid Integrity Check: Negative/Zero Head Count"]),
    ({**GOOD, "head_count": "12.5"}, ["Invalid Integrity Check: Non-integer Head Count"]),
    ({**GOOD, "head_count": ""}, ["Invalid Integrity Check: Non-integer Head Count"]),
    ({"region": "Midwest", "head_count": None}, ["Invalid Integrity Check: Non-integer Head Count"]),
    ({"region": "", "head_count": "-1"}, ["Missing Critical Data Element: Region",
                                          "Invalid Integrity Check: Negative/Zero Head Count"]),
])
def test_verify_row_rules(row, expected):
    assert verify_row(row) == expected
