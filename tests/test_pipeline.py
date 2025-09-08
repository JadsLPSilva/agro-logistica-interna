# -*- coding: utf-8 -*-
import runpy
import sys
import csv
from pathlib import Path
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
OUT = BASE / "outputs"
SCRIPTS = BASE / "scripts"

def test_generate_and_solve_end_to_end():
    runpy.run_path(str(SCRIPTS / "generate_synthetic_data.py"), run_name="__main__")
    runpy.run_path(str(SCRIPTS / "compute_rebalance_plan.py"), run_name="__main__")

    plan = OUT / "rebalance_plan.csv"
    status = OUT / "stock_status.csv"
    assert plan.exists() and status.exists()

    with plan.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        assert len(rows) >= 1
        assert set(["produto_id","to_filial_id","qtd","veiculo_id","dist_km"]).issubset(rows[0].keys())