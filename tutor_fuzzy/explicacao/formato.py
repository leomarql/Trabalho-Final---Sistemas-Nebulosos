"""Formatação de números no padrão brasileiro."""
from __future__ import annotations


def num(v: float, casas: int = 2) -> str:
    """0.9600 -> '0,96'; 19.8672 -> '19,87'; 5.0 -> '5'."""
    v = float(v)
    s = f"{v:.{casas}f}".rstrip("0").rstrip(".") if casas > 0 else f"{v:.0f}"
    if s in ("-0", ""):
        s = "0"
    return s.replace(".", ",")
