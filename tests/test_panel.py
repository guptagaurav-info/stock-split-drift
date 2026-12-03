import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from ssd.panel import split_factor, load_panel


def test_split_factor():
    assert split_factor("3:2") == 1.5 and split_factor("1:10") == 0.1


def _panel(tmp_path, px):
    mon = pd.date_range("2010-01-01", periods=len(px), freq="MS")
    df = pd.DataFrame({"symbol": "X", "mon": mon, "px": px, "dv_med": 1e6, "ndays": 21, "div": 0.0})
    p = tmp_path / "m.parquet"; df.to_parquet(p); return load_panel(str(p))


def test_forward_return_looks_ahead_exactly_12_months(tmp_path):
    px = [10 * 1.01 ** i for i in range(30)]
    m = _panel(tmp_path, px)
    assert abs(m.fwd12.iloc[0] - (px[12] / px[0] - 1)) < 1e-9
    assert abs(m.mom12.iloc[12] - (px[12] / px[0] - 1)) < 1e-9


def test_bad_print_is_dropped(tmp_path):
    px = [10.0] * 5 + [100.0] + [10.0] * 5
    m = _panel(tmp_path, px)
    assert np.isnan(m.ret.iloc[5])
