"""Sélection dispositif / cycle — miroir annexes.R (filter_by_disp, get_last_cycle)."""

from __future__ import annotations

from typing import Any, Iterable, Union

import pandas as pd

PathLike = Union[str, int]


def parse_disp_nums(disp_list: Iterable[PathLike]) -> list[int]:
    """Extrait les NumDisp depuis ['205', '23-...'] ou entiers."""
    out = []
    for d in disp_list:
        if isinstance(d, (int, float)) and not pd.isna(d):
            out.append(int(d))
            continue
        s = str(d)
        if "-" in s:
            s = s.split("-", 1)[0]
        out.append(int(s))
    return sorted(set(out))


def get_last_cycle(data: dict[str, Any], disp_list: Iterable[PathLike]) -> int:
    """Dernier cycle d'inventaire pour les dispositifs choisis."""
    nums = parse_disp_nums(disp_list)
    cycles: list[float] = []
    for name, obj in data.items():
        if isinstance(obj, pd.DataFrame) and {"NumDisp", "Cycle"}.issubset(obj.columns):
            sub = obj[obj["NumDisp"].isin(nums)]
            if len(sub):
                cycles.extend(sub["Cycle"].dropna().tolist())
    if not cycles:
        return 1
    return int(max(cycles))


def get_disp_cycles(data: dict[str, Any], disp_list: Iterable[PathLike]) -> list[int]:
    """Cycles d'inventaire présents pour les dispositifs (tri croissant)."""
    nums = parse_disp_nums(disp_list)
    found: set[int] = set()
    for obj in data.values():
        if isinstance(obj, pd.DataFrame) and {"NumDisp", "Cycle"}.issubset(obj.columns):
            sub = obj[obj["NumDisp"].isin(nums)]
            if not sub.empty:
                found.update(int(x) for x in sub["Cycle"].dropna().unique())
    if not found:
        return [1]
    return sorted(found)


def filter_tables_by_disp(
    data: dict[str, Any],
    table_names: Iterable[str],
    disp_list: Iterable[PathLike],
    last_cycle: int,
) -> None:
    """Filtre les tables en place (équivalent filter_by_disp)."""
    nums = parse_disp_nums(disp_list)
    for name in table_names:
        if name not in data:
            continue
        obj = data[name]
        if isinstance(obj, pd.DataFrame):
            if obj.empty or "NumDisp" not in obj.columns:
                continue
            tmp = obj[obj["NumDisp"].isin(nums)].copy()
            if "Cycle" in tmp.columns:
                tmp = tmp[tmp["Cycle"] <= last_cycle]
            if last_cycle == 1:
                for col in ("AcctGper", "AcctVper", "AcctD"):
                    if col in tmp.columns:
                        tmp = tmp.drop(columns=[col])
            data[name] = tmp
        elif isinstance(obj, dict):
            new_dict: dict[str, Any] = {}
            for key, tab in obj.items():
                if isinstance(tab, pd.DataFrame) and not tab.empty and "NumDisp" in tab.columns:
                    t = tab[tab["NumDisp"].isin(nums)].copy()
                    if "Cycle" in t.columns:
                        t = t[t["Cycle"] <= last_cycle]
                    if last_cycle == 1:
                        for col in ("AcctGper", "AcctVper", "AcctD"):
                            if col in t.columns:
                                t = t.drop(columns=[col])
                    new_dict[key] = t
                else:
                    new_dict[key] = tab
            data[name] = new_dict
        elif isinstance(obj, list):
            new_list = []
            for tab in obj:
                if isinstance(tab, pd.DataFrame) and not tab.empty and "NumDisp" in tab.columns:
                    t = tab[tab["NumDisp"].isin(nums)].copy()
                    if "Cycle" in t.columns:
                        t = t[t["Cycle"] <= last_cycle]
                    new_list.append(t)
                else:
                    new_list.append(tab)
            data[name] = new_list
