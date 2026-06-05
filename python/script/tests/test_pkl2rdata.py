"""Tests export pickle → Rdata."""

import pickle
import tempfile
from pathlib import Path

import pandas as pd

from python.script.io_rdata import save_rdata  # noqa: F401 — used in tests
from python.script.psdrf_pkl2rdata import export_pickle_to_rdata

try:
    import rdata
except ImportError:
    rdata = None


def test_mixed_object_column_to_rdata():
    if rdata is None:
        return
    import tempfile

    df = pd.DataFrame({"CodeEcolo": [1, "EP11", float("nan")]})
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "t.Rdata"
        save_rdata(path, {"test": df})
        back = rdata.read_rda(str(path))
        vals = list(back["test"]["CodeEcolo"])
        assert vals[0] in ("1", 1)
        assert vals[1] in ("EP11", "EP11")
        assert pd.isna(vals[2]) or vals[2] is None


def test_roundtrip_tabpla():
    if rdata is None:
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        pkl = tmp_path / "psdrfTablesElaboreesPlac.pkl"
        rda = tmp_path / "psdrfTablesElaboreesPlac.Rdata"
        payload = {
            "TabPla": {
                "psdrfPlaTot_": pd.DataFrame(
                    {"NumDisp": [239], "Nha": [1.0]}
                )
            }
        }
        with pkl.open("wb") as fh:
            pickle.dump(payload, fh)
        export_pickle_to_rdata(pkl, rda)
        assert rda.is_file()
        back = rdata.read_rda(str(rda))
        assert "TabPla" in back
        assert "psdrfPlaTot_" in back["TabPla"]
