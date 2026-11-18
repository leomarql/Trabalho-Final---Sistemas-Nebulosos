"""Relações nebulosas, composição e o modus ponens generalizado em universos
discretos (slides "Relação Nebulosa e Inferência Nebulosa")."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .operadores import t_minimo, t_norma


def produto_cartesiano(mu_a, mu_b, t: Callable = t_minimo) -> np.ndarray:
    """R(x, y) = T(mu_A(x), mu_B(y)). Linhas indexadas por x, colunas por y."""
    a = np.asarray(mu_a, dtype=float)[:, None]
    b = np.asarray(mu_b, dtype=float)[None, :]
    return t(a, b)


def composicao(r, s, tipo: str = "max-min") -> np.ndarray:
    """Composição R o S de R(X, Y) e S(Y, Z).

    tipo: "max-min", "max-produto" ou "max-<t-norma>" (ex.: "max-produto_limitado").
    Se r for um vetor (conjunto em X), devolve um vetor em Z.
    """
    r = np.asarray(r, dtype=float)
    s = np.asarray(s, dtype=float)
    vetor = r.ndim == 1
    if vetor:
        r = r[None, :]
    if r.shape[1] != s.shape[0]:
        raise ValueError(f"dimensões incompatíveis: {r.shape} o {s.shape}")
    if not tipo.startswith("max-"):
        raise ValueError("tipo deve ser 'max-<t-norma>'")
    t = t_norma(tipo[4:])
    # T(r[i,k], s[k,j]) para todo i,k,j e depois max em k
    m = t(r[:, :, None], s[None, :, :]).max(axis=1)
    return m[0] if vetor else m


@dataclass
class ResultadoDiscreto:
    graus_disparo: list[float]          # w_i = max_x min(A'(x), A_i(x))
    conclusoes_regras: list[np.ndarray]  # B'_i = min(w_i, B_i)
    conclusao: np.ndarray                # B' = max_i B'_i


def inferencia_mamdani_discreta(regras: list[tuple], a_linha) -> ResultadoDiscreto:
    """Modus ponens generalizado com várias regras "Se x é A_i então y é B_i".

    Cada regra é interpretada como a relação R_i = A_i x B_i (mínimo), a
    conclusão de cada regra é B'_i = A' o R_i (composição max-min) e as
    conclusões são agregadas pelo máximo.
    """
    a_linha = np.asarray(a_linha, dtype=float)
    ws, parciais = [], []
    for a_i, b_i in regras:
        r_i = produto_cartesiano(a_i, b_i)
        b_parcial = composicao(a_linha, r_i, "max-min")
        ws.append(float(np.max(np.minimum(a_linha, np.asarray(a_i, dtype=float)))))
        parciais.append(b_parcial)
    return ResultadoDiscreto(ws, parciais, np.max(np.vstack(parciais), axis=0))
