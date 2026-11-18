"""Métodos de defuzzificação sobre um conjunto amostrado (x, mu).

Seguem as fórmulas discretas da função `defuzz` do MATLAB, exceto o menor e o
maior dos máximos, que aqui seguem a definição do livro (menor e maior valor de x
com pertinência máxima). O MATLAB escolhe pelo menor e maior valor absoluto, o que
só muda o resultado quando o platô do máximo atravessa o zero.
"""
from __future__ import annotations

import numpy as np

TOL = 1e-9


def _checa(x, mu):
    x = np.asarray(x, dtype=float)
    mu = np.asarray(mu, dtype=float)
    if x.shape != mu.shape:
        raise ValueError("x e mu devem ter o mesmo tamanho")
    if np.sum(mu) <= 0:
        raise ValueError("conjunto vazio: área total nula, não há como defuzzificar")
    return x, mu


def centroide(x, mu) -> float:
    """Centro de gravidade: sum(x mu) / sum(mu)."""
    x, mu = _checa(x, mu)
    return float(np.sum(x * mu) / np.sum(mu))


def bissetriz(x, mu) -> float:
    """Primeiro ponto em que a área acumulada atinge metade da área total."""
    x, mu = _checa(x, mu)
    acum = np.cumsum(mu)
    k = int(np.searchsorted(acum, acum[-1] / 2.0 - TOL))
    return float(x[k])


def _maximos(x, mu):
    x, mu = _checa(x, mu)
    return x[mu >= mu.max() - TOL]


def media_dos_maximos(x, mu) -> float:
    """MOM: média dos pontos de pertinência máxima."""
    return float(np.mean(_maximos(x, mu)))


def menor_dos_maximos(x, mu) -> float:
    """SOM: menor ponto de pertinência máxima."""
    return float(np.min(_maximos(x, mu)))


def maior_dos_maximos(x, mu) -> float:
    """LOM: maior ponto de pertinência máxima."""
    return float(np.max(_maximos(x, mu)))


METODOS = {
    "centroide": ("Centro de gravidade (centroide)", centroide),
    "bissetriz": ("Bissetriz da área", bissetriz),
    "mom": ("Média dos máximos (MOM)", media_dos_maximos),
    "som": ("Menor dos máximos (SOM)", menor_dos_maximos),
    "lom": ("Maior dos máximos (LOM)", maior_dos_maximos),
}

FORMULAS = {
    "centroide": r"y^*=\frac{\sum_i y_i\,\mu(y_i)}{\sum_i \mu(y_i)}",
    "bissetriz": r"\sum_{y_i\le y^*}\mu(y_i)\approx\sum_{y_i> y^*}\mu(y_i)",
    "mom": r"y^*=\operatorname{média}\{y_i : \mu(y_i)=\max\mu\}",
    "som": r"y^*=\min\{y_i : \mu(y_i)=\max\mu\}",
    "lom": r"y^*=\max\{y_i : \mu(y_i)=\max\mu\}",
}


def defuzzificar(x, mu, metodo: str = "centroide") -> float:
    try:
        f = METODOS[metodo][1]
    except KeyError:
        raise ValueError(f"método desconhecido: {metodo!r}. Opções: {list(METODOS)}") from None
    return f(x, mu)
