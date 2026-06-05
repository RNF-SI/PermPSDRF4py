#!/usr/bin/env python
"""Compare Tableaux Python vs reference R (dispositif 205 par defaut)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.agreg_plac_core import RESULTS_VARS
from python.script.io_paths import RDATA_TABLES_ELAB, tables_dir
from python.script.io_storage import load_pickle

DIM_ATTRS = {
    "Essence",
    "EssReg",
    "EssRegPar",
    "Classe",
    "Cat",
    "CodeEcolo",
    "CodeSanit",
    "Coupe",
    "StadeD",
    "StadeE",
    "Type",
}
SKIP_COLS = {
    "PoidsPlacettes",
    "NbrePlacettes",
    "PoidsPlacettes_Acct",
    "NbrePlacettes_Acct",
}

RSCRIPT = Path(r"C:\Program Files\R\R-4.5.3\bin\Rscript.exe")
NUMERIC_TOL = 1e-3


def _r_path(path: Path) -> str:
    s = str(path).replace("\\", "/")
    unc = "//SRVDATA-RNF/COMMUN/EUGENIE/PSDRF/BDDFORET/PermPSDRF4py"
    if s.upper().startswith(unc.upper()):
        s = "K:/EUGENIE/PSDRF/BDDFORET/PermPSDRF4py" + s[len(unc) :]
    return s


def _export_r_tableaux(rdata_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(RSCRIPT),
            str(_r_path(ROOT / "python/script/export_tableaux_r.R")),
            _r_path(rdata_path),
            _r_path(out_dir),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def _load_r_tableaux(rdata_path: Path, cache_dir: Path) -> dict[str, pd.DataFrame]:
    if not cache_dir.exists() or not any(cache_dir.glob("*.csv")):
        print(f"Export R -> {cache_dir}")
        _export_r_tableaux(rdata_path, cache_dir)
    return {p.stem: pd.read_csv(p) for p in sorted(cache_dir.glob("*.csv"))}


def _load_py_tableaux(rep: Path) -> dict[str, pd.DataFrame]:
    data = load_pickle(tables_dir(rep) / RDATA_TABLES_ELAB.replace(".Rdata", ".pkl"))
    tab = data.get("Tableaux", {})
    return tab if isinstance(tab, dict) else {}


def _norm_key_value(val: object, col: str = "") -> object:
    """Harmonise une cle de jointure (valeur par valeur, comme compare_agreg_arbres)."""
    if col == "Coupe":
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return ""
        if str(val).strip() == "":
            return ""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    if col == "Classe":
        num = pd.to_numeric(val, errors="coerce")
        if pd.notna(num):
            f = float(num)
            return str(int(f)) if f == int(f) else str(f)
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val)
        if f == int(f):
            return str(int(f))
        return str(f)
    s = str(val).strip()
    return np.nan if s in ("", "nan", "None", "<NA>") else s


def _norm_key(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(dtype=object)
    return df[col].map(lambda v, c=col: _norm_key_value(v, c))


def _compare_one(name: str, py_df: pd.DataFrame, r_df: pd.DataFrame) -> dict:
    info = {"name": name, "ok": True, "detail": ""}
    py_df = py_df.copy()
    r_df = r_df.copy()
    if len(py_df) != len(r_df):
        info["ok"] = False
        info["detail"] = f"lignes Py={len(py_df)} R={len(r_df)}"
        return info
    keys = [c for c in ("NumDisp", "Disp", "Cycle") if c in py_df.columns and c in r_df.columns]
    keys += [
        c
        for c in DIM_ATTRS
        if c in py_df.columns and c in r_df.columns and c not in keys
    ]
    if not keys:
        return info
    for k in keys:
        py_df[k] = _norm_key(py_df, k)
        r_df[k] = _norm_key(r_df, k)
    m = py_df.merge(r_df, on=keys, how="outer", suffixes=("_py", "_r"), indicator=True)
    if (m["_merge"] != "both").any():
        info["ok"] = False
        info["detail"] = f"cles non alignees ({m['_merge'].value_counts().to_dict()})"
        return info

    def _is_metric(col: str) -> bool:
        if col in SKIP_COLS:
            return False
        if col in RESULTS_VARS:
            return True
        if col.startswith("CV_"):
            return col[3:] in RESULTS_VARS
        if col.startswith("Er_"):
            return col[3:] in RESULTS_VARS
        return False

    num_cols = [c for c in py_df.columns if c in r_df.columns and _is_metric(c)]
    inn = py_df.merge(r_df, on=keys, suffixes=("_py", "_r"))
    for col in num_cols:
        cp, cr = f"{col}_py", f"{col}_r"
        if cp not in inn.columns or cr not in inn.columns:
            continue
        d = (inn[cp].astype(float) - inn[cr].astype(float)).abs()
        ok = (d < NUMERIC_TOL) | (inn[cp].isna() & inn[cr].isna())
        if int(ok.sum()) != len(inn):
            info["ok"] = False
            info["detail"] = f"{col}: {len(inn) - int(ok.sum())}/{len(inn)} ecarts"
            return info
    return info


def compare_tableaux(rep: Path, num_disp: int) -> int:
    rep = ROOT / "data"
    r_path = rep / "tables" / f"{num_disp}-tables" / RDATA_TABLES_ELAB
    cache = rep / "tables" / f"{num_disp}-tables" / "tableaux_r_csv"
    r_tab = _load_r_tableaux(r_path.with_suffix(".Rdata"), cache)
    py_tab = _load_py_tableaux(rep)

    common = sorted(set(r_tab) & set(py_tab))
    print(f"\n{'='*60}\nTableaux dispositif {num_disp}\n{'='*60}")
    print(f"  R: {len(r_tab)} | Python: {len(py_tab)} | communes: {len(common)}")

    ok_n = 0
    bad = []
    for name in common:
        res = _compare_one(name, py_tab[name], r_tab[name])
        if res["ok"]:
            ok_n += 1
        else:
            bad.append(res)

    print(f"  Parite: {ok_n}/{len(common)} OK")
    if bad:
        for b in bad[:20]:
            print(f"    - {b['name']}: {b['detail']}")
        return 1
    print("  Parite Tableaux OK")
    return 0


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rep", type=Path, default=ROOT / "data")
    p.add_argument("--disp", type=int, default=205)
    args = p.parse_args()
    sys.exit(compare_tableaux(args.rep.resolve(), args.disp))


if __name__ == "__main__":
    main()
