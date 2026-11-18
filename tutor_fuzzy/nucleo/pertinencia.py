"""Funções de pertinência.

As definições e a ordem dos parâmetros seguem o Fuzzy Logic Toolbox do MATLAB,
que é o usado nos slides da disciplina (trimf, trapmf, gaussmf, gbellmf, sigmf).
Todas aceitam escalares ou vetores NumPy e devolvem um array de floats em [0, 1].
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np


def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def trimf(x, params: Sequence[float]) -> np.ndarray:
    """Triangular, parâmetros [a, b, c] com a <= b <= c.

    mu(x) = max(min((x - a)/(b - a), (c - x)/(c - b)), 0)
    """
    a, b, c = map(float, params)
    if not a <= b <= c:
        raise ValueError(f"trimf exige a <= b <= c, recebeu {params}")
    x = _arr(x)
    y = np.zeros_like(x)
    if a != b:
        i = (a < x) & (x < b)
        y[i] = (x[i] - a) / (b - a)
    if b != c:
        i = (b < x) & (x < c)
        y[i] = (c - x[i]) / (c - b)
    y[x == b] = 1.0
    return y


def trapmf(x, params: Sequence[float]) -> np.ndarray:
    """Trapezoidal, parâmetros [a, b, c, d] com a <= b <= c <= d.

    mu(x) = max(min((x - a)/(b - a), 1, (d - x)/(d - c)), 0)
    """
    a, b, c, d = map(float, params)
    if not a <= b <= c <= d:
        raise ValueError(f"trapmf exige a <= b <= c <= d, recebeu {params}")
    x = _arr(x)
    y1 = np.ones_like(x)
    y1[x < a] = 0.0
    if a != b:
        i = (a <= x) & (x < b)
        y1[i] = (x[i] - a) / (b - a)
    y2 = np.ones_like(x)
    y2[x > d] = 0.0
    if c != d:
        i = (c < x) & (x <= d)
        y2[i] = (d - x[i]) / (d - c)
    return np.minimum(y1, y2)


def gaussmf(x, params: Sequence[float]) -> np.ndarray:
    """Gaussiana, parâmetros [sigma, c] (ordem do MATLAB).

    mu(x) = exp(-(x - c)^2 / (2 sigma^2))
    """
    sigma, c = map(float, params)
    if sigma <= 0:
        raise ValueError("gaussmf exige sigma > 0")
    x = _arr(x)
    return np.exp(-((x - c) ** 2) / (2 * sigma ** 2))


def gbellmf(x, params: Sequence[float]) -> np.ndarray:
    """Sino generalizada, parâmetros [a, b, c].

    mu(x) = 1 / (1 + |(x - c)/a|^(2b))
    """
    a, b, c = map(float, params)
    if a == 0:
        raise ValueError("gbellmf exige a != 0")
    x = _arr(x)
    return 1.0 / (1.0 + np.abs((x - c) / a) ** (2 * b))


def sigmf(x, params: Sequence[float]) -> np.ndarray:
    """Sigmoidal, parâmetros [a, c].

    mu(x) = 1 / (1 + exp(-a (x - c)))
    """
    a, c = map(float, params)
    x = _arr(x)
    with np.errstate(over="ignore"):
        return 1.0 / (1.0 + np.exp(-a * (x - c)))


def singleton(x, params: Sequence[float]) -> np.ndarray:
    """Singleton em x0: mu(x0) = 1 e mu(x) = 0 nos demais pontos."""
    (x0,) = map(float, params)
    x = _arr(x)
    return np.isclose(x, x0).astype(float)


@dataclass(frozen=True)
class TipoPertinencia:
    nome: str
    funcao: Callable
    parametros: tuple[str, ...]
    formula: str  # LaTeX


TIPOS: dict[str, TipoPertinencia] = {
    "trimf": TipoPertinencia(
        "Triangular", trimf, ("a", "b", "c"),
        r"\mu(x)=\max\left(\min\left(\frac{x-a}{b-a},\frac{c-x}{c-b}\right),0\right)"),
    "trapmf": TipoPertinencia(
        "Trapezoidal", trapmf, ("a", "b", "c", "d"),
        r"\mu(x)=\max\left(\min\left(\frac{x-a}{b-a},1,\frac{d-x}{d-c}\right),0\right)"),
    "gaussmf": TipoPertinencia(
        "Gaussiana", gaussmf, ("sigma", "c"),
        r"\mu(x)=\exp\left(-\frac{(x-c)^2}{2\sigma^2}\right)"),
    "gbellmf": TipoPertinencia(
        "Sino generalizada", gbellmf, ("a", "b", "c"),
        r"\mu(x)=\frac{1}{1+\left|\frac{x-c}{a}\right|^{2b}}"),
    "sigmf": TipoPertinencia(
        "Sigmoidal", sigmf, ("a", "c"),
        r"\mu(x)=\frac{1}{1+e^{-a(x-c)}}"),
    "singleton": TipoPertinencia(
        "Singleton", singleton, ("x0",),
        r"\mu(x)=\begin{cases}1 & x=x_0\\0 & x\neq x_0\end{cases}"),
}


@dataclass
class FuncaoPertinencia:
    """Uma função de pertinência com tipo e parâmetros fixos."""

    tipo: str
    params: list[float] = field(default_factory=list)

    def __post_init__(self):
        if self.tipo not in TIPOS:
            raise ValueError(f"tipo desconhecido: {self.tipo!r}. Opções: {list(TIPOS)}")
        esperado = len(TIPOS[self.tipo].parametros)
        if len(self.params) != esperado:
            raise ValueError(
                f"{self.tipo} espera {esperado} parâmetros {TIPOS[self.tipo].parametros}, "
                f"recebeu {len(self.params)}")
        self.params = [float(p) for p in self.params]
        # valida chamando uma vez
        TIPOS[self.tipo].funcao(np.array([0.0]), self.params)

    def __call__(self, x) -> np.ndarray:
        return TIPOS[self.tipo].funcao(x, self.params)

    def grau(self, x: float) -> float:
        return float(self(np.array([x]))[0])

    def descricao(self) -> str:
        return f"{self.tipo}({', '.join(f'{p:g}' for p in self.params)})"

    def para_dict(self) -> dict:
        return {"tipo": self.tipo, "params": list(self.params)}
