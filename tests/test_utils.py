# -*- coding: utf-8 -*-
import sys
from pathlib import Path
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from scripts.utils import haversine_km

def test_haversine_zero():
    assert haversine_km(-12.0, -55.0, -12.0, -55.0) == 0.0

def test_haversine_symmetry():
    d1 = haversine_km(-12.5, -55.3, -13.1, -55.9)
    d2 = haversine_km(-13.1, -55.9, -12.5, -55.3)
    assert abs(d1 - d2) < 1e-9

def test_haversine_sp_rio_range():
    sp = (-23.5505, -46.6333)
    rio = (-22.9068, -43.1729)
    d = haversine_km(sp[0], sp[1], rio[0], rio[1])
    assert 300.0 < d < 450.0