"""Utilitaires LaTeX (chemins, échappement)."""

from __future__ import annotations

from pathlib import Path


def latex_path(path: Path | str) -> str:
    """Chemin absolu utilisable dans \\includegraphics (slashes forward)."""
    return Path(path).resolve().as_posix()


def latex_escape(text: str) -> str:
    """Échappe les caractères spéciaux LaTeX dans du texte courant."""
    replacements = (
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    )
    out = str(text)
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def includegraphics_if_exists(
    path: Path | None,
    *,
    height: str | None = None,
    width: str | None = None,
) -> str:
    """Produit une ligne \\includegraphics ou un commentaire si fichier absent."""
    if path is None or not path.is_file():
        return "% image absente"
    opts: list[str] = []
    if height:
        opts.append(f"height={height}")
    if width:
        opts.append(f"width={width}")
    opt_str = f"[{','.join(opts)}]" if opts else ""
    return rf"\includegraphics{opt_str}{{{latex_path(path)}}}"
