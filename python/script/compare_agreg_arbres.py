#!/usr/bin/env python
"""Compare TabPla Python vs reference R (dispositif 205 par defaut)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.io_paths import (
    RDATA_TABLES_ELAB_PLAC,
    reference_tables_dir,
    tables_dir,
)
from python.script.io_storage import load_pickle

RSCRIPT = Path(r"C:\Program Files\R\R-4.5.3\bin\Rscript.exe")
NUMERIC_TOL = 1e-4
MEASURE_COLS = {
    "Nha", "Gha", "Vha", "VhaIFN", "VhaBMT", "AcctV", "AcctVper", "AcctG", "AcctGper",
    "Recouv", "Classe1Ha", "Classe2Ha", "Classe3Ha",
    "BMSinf", "BMSsup", "BMPinf", "BMPsup",
}


def _r_path(path: Path) -> str:
    """Chemin lisible par Rscript (evite UNC si le projet est sur K:)."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    s = str(p).replace("\\", "/")
    unc = "//SRVDATA-RNF/COMMUN/EUGENIE/PSDRF/BDDFORET/PermPSDRF4py"
    if s.upper().startswith(unc.upper()):
        s = "K:/EUGENIE/PSDRF/BDDFORET/PermPSDRF4py" + s[len(unc) :]
    return s


def _export_r_tabpla_csv(rdata_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    r_script = ROOT / "python" / "script" / "export_tabpla_r.R"
    subprocess.run(
        [str(RSCRIPT), str(_r_path(r_script)), _r_path(rdata_path), _r_path(out_dir)],
        check=True,
        capture_output=True,
        text=True,
    )


def _load_r_tabpla(rdata_path: Path, cache_dir: Path) -> dict[str, pd.DataFrame]:
    if not cache_dir.exists() or not any(cache_dir.glob("*.csv")):
        print(f"Export R -> {cache_dir}")
        _export_r_tabpla_csv(rdata_path, cache_dir)
    out: dict[str, pd.DataFrame] = {}
    for p in sorted(cache_dir.glob("*.csv")):
        out[p.stem] = pd.read_csv(p)
    return out


def _load_py_tabpla(rep: Path) -> dict[str, pd.DataFrame]:
    path = tables_dir(rep) / RDATA_TABLES_ELAB_PLAC.replace(".Rdata", ".pkl")
    data = load_pickle(path)
    tab = data.get("TabPla", {})
    return tab if isinstance(tab, dict) else {}


def _norm_key_value(val: object, col: str = "") -> object:
    if col == "Coupe":
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return ""
        if str(val).strip() == "":
            return ""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val)
        if f == int(f):
            return str(int(f))
        return str(f)
    s = str(val).strip()
    return np.nan if s in ("", "nan", "None", "<NA>") else s


def _harmonize(df: pd.DataFrame, num_disp: int) -> pd.DataFrame:
    out = df.copy()
    if "NumDisp" in out.columns:
        out["NumDisp"] = pd.to_numeric(out["NumDisp"], errors="coerce")
        out = out[out["NumDisp"] == num_disp]
    if "NumPlac" in out.columns:
        out["NumPlac"] = out["NumPlac"].map(lambda v: _norm_key_value(v, "NumPlac"))
    if "Cycle" in out.columns:
        out["Cycle"] = pd.to_numeric(out["Cycle"], errors="coerce")
    for c in out.columns:
        if c in ("NumDisp", "Cycle") or c in MEASURE_COLS:
            continue
        out[c] = out[c].map(lambda v, col=c: _norm_key_value(v, col))
    return out.reset_index(drop=True)


def _merge_keys(py_df: pd.DataFrame, r_df: pd.DataFrame) -> list[str]:
    base = ["NumDisp", "NumPlac", "Cycle"]
    extra = [
        c
        for c in py_df.columns
        if c in r_df.columns and c not in base and c not in MEASURE_COLS
    ]
    return [c for c in base + extra if c in py_df.columns and c in r_df.columns]


def _compare_table(
    name: str, py_df: pd.DataFrame, r_df: pd.DataFrame, num_disp: int
) -> dict:
    py_df = _harmonize(py_df, num_disp)
    r_df = _harmonize(r_df, num_disp)
    keys = _merge_keys(py_df, r_df)
    info = {
        "name": name,
        "n_py": len(py_df),
        "n_r": len(r_df),
        "ok": True,
        "detail": "",
    }
    if not keys:
        return info
    m = py_df.merge(r_df, on=keys, how="outer", indicator=True)
    only_py = int((m["_merge"] == "left_only").sum())
    only_r = int((m["_merge"] == "right_only").sum())
    if only_py or only_r:
        info["ok"] = False
        info["detail"] = f"cles: Py seul {only_py}, R seul {only_r} (Py {len(py_df)} / R {len(r_df)} lignes)"
        return info
    if len(py_df) != len(r_df):
        info["detail"] = f"lignes Py={len(py_df)} R={len(r_df)} (cles OK)"
    inn = py_df.merge(r_df, on=keys, suffixes=("_py", "_r"))
    num_cols = [
        c
        for c in py_df.columns
        if c in r_df.columns
        and pd.api.types.is_numeric_dtype(py_df[c])
        and c not in keys
    ]
    for col in num_cols:
        cp, cr = f"{col}_py", f"{col}_r"
        if cp not in inn.columns or cr not in inn.columns:
            continue
        d = (inn[cp].astype(float) - inn[cr].astype(float)).abs()
        ok = (d < NUMERIC_TOL) | (inn[cp].isna() & inn[cr].isna())
        if int(ok.sum()) != len(inn):
            info["ok"] = False
            bad = len(inn) - int(ok.sum())
            info["detail"] = f"{col}: {bad}/{len(inn)} ecarts"
            return info
    return info


def compare_tabpla(rep: Path, num_disp: int, refresh_r_cache: bool = False) -> int:
    rep = ROOT / "data" if (ROOT / "data" / "tables").exists() else rep
    r_path = ROOT / "data" / "tables" / f"{num_disp}-tables" / RDATA_TABLES_ELAB_PLAC
    cache = ROOT / "data" / "tables" / f"{num_disp}-tables" / "tabpla_r_csv"
    if refresh_r_cache and cache.exists():
        for f in cache.glob("*.csv"):
            f.unlink()
    r_tab = _load_r_tabpla(r_path, cache)
    py_tab = _load_py_tabpla(rep)
    py_tab = {k: _harmonize(v, num_disp) for k, v in py_tab.items()}

    names_r = set(r_tab.keys())
    names_py = set(py_tab.keys())
    print(f"\n{'='*60}\nTabPla dispositif {num_disp}\n{'='*60}")
    print(f"  Tables R: {len(names_r)} | Python: {len(names_py)}")
    missing_py = sorted(names_r - names_py)
    extra_py = sorted(names_py - names_r)
    if missing_py:
        print(f"  Manquantes en Python ({len(missing_py)}): {missing_py[:5]}...")
    if extra_py:
        print(f"  En plus en Python ({len(extra_py)}): {extra_py[:5]}...")

    common = sorted(names_r & names_py)
    ok_n = 0
    bad: list[dict] = []
    for name in common:
        res = _compare_table(name, py_tab[name], r_tab[name], num_disp)
        if res["ok"]:
            ok_n += 1
        else:
            bad.append(res)

    print(f"\n  Parite sur {len(common)} tables communes: {ok_n}/{len(common)} OK")
    if bad:
        print(f"  Echecs ({len(bad)}):")
        for b in bad[:25]:
            print(f"    - {b['name']}: {b['detail']}")
        if len(bad) > 25:
            print(f"    ... et {len(bad) - 25} autres")
        return 1
    if missing_py or extra_py:
        return 1
    print("  Parite TabPla OK")
    return 0


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rep", type=Path, default=ROOT / "data")
    p.add_argument("--disp", type=int, default=205)
    p.add_argument("--refresh-r", action="store_true")
    args = p.parse_args()
    sys.exit(compare_tabpla(args.rep.resolve(), args.disp, args.refresh_r))


if __name__ == "__main__":
    main()
