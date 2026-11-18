"""Operadores nebulosos: complementos, t-normas, s-normas, modificadores e
propriedades de conjuntos (suporte, núcleo, altura, alfa-corte, convexidade).

Os nomes e definições seguem os slides "Conjuntos Nebulosos" da disciplina.
"""
from __future__ import annotations

from typing import Callable

import numpy as np


def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


# ---------------------------------------------------------------------------
# Complementos
# ---------------------------------------------------------------------------
def complemento_zadeh(a):
    """N(a) = 1 - a"""
    return 1.0 - _arr(a)


def complemento_sugeno(a, lam: float = 0.0):
    """N(a) = (1 - a) / (1 + lambda a), lambda > -1"""
    if lam <= -1:
        raise ValueError("Sugeno exige lambda > -1")
    a = _arr(a)
    return (1.0 - a) / (1.0 + lam * a)


def complemento_yager(a, w: float = 1.0):
    """N(a) = (1 - a^w)^(1/w), w > 0"""
    if w <= 0:
        raise ValueError("Yager exige w > 0")
    a = _arr(a)
    return np.clip(1.0 - a ** w, 0.0, 1.0) ** (1.0 / w)


# ---------------------------------------------------------------------------
# t-normas (interseção)
# ---------------------------------------------------------------------------
def t_minimo(a, b):
    return np.minimum(_arr(a), _arr(b))


def t_produto(a, b):
    return _arr(a) * _arr(b)


def t_produto_limitado(a, b):
    """max(0, a + b - 1)"""
    return np.maximum(0.0, _arr(a) + _arr(b) - 1.0)


def t_produto_drastico(a, b):
    """a se b = 1; b se a = 1; 0 caso contrário"""
    a, b = np.broadcast_arrays(_arr(a), _arr(b))
    return np.where(b == 1.0, a, np.where(a == 1.0, b, 0.0))


# ---------------------------------------------------------------------------
# s-normas (união)
# ---------------------------------------------------------------------------
def s_maximo(a, b):
    return np.maximum(_arr(a), _arr(b))


def s_soma_probabilistica(a, b):
    """a + b - a b"""
    a, b = _arr(a), _arr(b)
    return a + b - a * b


def s_soma_limitada(a, b):
    """min(1, a + b)"""
    return np.minimum(1.0, _arr(a) + _arr(b))


def s_soma_drastica(a, b):
    """a se b = 0; b se a = 0; 1 caso contrário"""
    a, b = np.broadcast_arrays(_arr(a), _arr(b))
    return np.where(b == 0.0, a, np.where(a == 0.0, b, 1.0))


T_NORMAS: dict[str, tuple[str, Callable]] = {
    "min": ("Mínimo", t_minimo),
    "produto": ("Produto algébrico", t_produto),
    "produto_limitado": ("Produto limitado", t_produto_limitado),
    "produto_drastico": ("Produto drástico", t_produto_drastico),
}

S_NORMAS: dict[str, tuple[str, Callable]] = {
    "max": ("Máximo", s_maximo),
    "soma_probabilistica": ("Soma probabilística", s_soma_probabilistica),
    "soma_limitada": ("Soma limitada", s_soma_limitada),
    "soma_drastica": ("Soma drástica", s_soma_drastica),
}

# Pares duais em relação ao complemento de Zadeh (leis de De Morgan).
DUAIS = {
    "min": "max",
    "produto": "soma_probabilistica",
    "produto_limitado": "soma_limitada",
    "produto_drastico": "soma_drastica",
}

FORMULAS = {
    "min": r"T(a,b)=\min(a,b)",
    "produto": r"T(a,b)=a\cdot b",
    "produto_limitado": r"T(a,b)=\max(0,\,a+b-1)",
    "produto_drastico": r"T(a,b)=\begin{cases}a & b=1\\ b & a=1\\ 0 & \text{caso contrário}\end{cases}",
    "max": r"S(a,b)=\max(a,b)",
    "soma_probabilistica": r"S(a,b)=a+b-a\cdot b",
    "soma_limitada": r"S(a,b)=\min(1,\,a+b)",
    "soma_drastica": r"S(a,b)=\begin{cases}a & b=0\\ b & a=0\\ 1 & \text{caso contrário}\end{cases}",
    "zadeh": r"N(a)=1-a",
    "sugeno": r"N_\lambda(a)=\frac{1-a}{1+\lambda a},\ \lambda>-1",
    "yager": r"N_w(a)=(1-a^w)^{1/w},\ w>0",
}


def t_norma(nome: str) -> Callable:
    try:
        return T_NORMAS[nome][1]
    except KeyError:
        raise ValueError(f"t-norma desconhecida: {nome!r}. Opções: {list(T_NORMAS)}") from None


def s_norma(nome: str) -> Callable:
    try:
        return S_NORMAS[nome][1]
    except KeyError:
        raise ValueError(f"s-norma desconhecida: {nome!r}. Opções: {list(S_NORMAS)}") from None


def reduz(op: Callable, valores):
    """Aplica um operador binário associativo a uma lista de graus."""
    valores = list(valores)
    if not valores:
        raise ValueError("lista vazia")
    acc = _arr(valores[0])
    for v in valores[1:]:
        acc = op(acc, v)
    return acc


# ---------------------------------------------------------------------------
# Modificadores linguísticos (hedges)
# ---------------------------------------------------------------------------
def muito(mu):
    """Concentração: mu^2"""
    return _arr(mu) ** 2


def extremamente(mu):
    return _arr(mu) ** 3


def mais_ou_menos(mu):
    """Dilatação: mu^0.5"""
    return np.sqrt(_arr(mu))


def intensificacao(mu):
    """Intensificação de contraste: 2mu^2 se mu <= 0.5, 1 - 2(1-mu)^2 caso contrário."""
    mu = _arr(mu)
    return np.where(mu <= 0.5, 2 * mu ** 2, 1 - 2 * (1 - mu) ** 2)


MODIFICADORES = {
    "muito": ("muito (concentração, μ²)", muito),
    "extremamente": ("extremamente (μ³)", extremamente),
    "mais_ou_menos": ("mais ou menos (dilatação, √μ)", mais_ou_menos),
    "intensificacao": ("intensificação de contraste", intensificacao),
}


# ---------------------------------------------------------------------------
# Propriedades de um conjunto amostrado em um universo discreto x
# ---------------------------------------------------------------------------
TOL = 1e-9


def altura(mu) -> float:
    return float(np.max(_arr(mu)))


def eh_normal(mu) -> bool:
    return altura(mu) >= 1.0 - TOL


def suporte(x, mu) -> np.ndarray:
    """Pontos com mu(x) > 0."""
    return _arr(x)[_arr(mu) > TOL]


def nucleo(x, mu) -> np.ndarray:
    """Pontos com mu(x) = 1."""
    return _arr(x)[_arr(mu) >= 1.0 - TOL]


def alfa_corte(x, mu, alfa: float, estrito: bool = False) -> np.ndarray:
    """A_alfa = {x | mu(x) >= alfa} (ou > alfa, se estrito)."""
    x, mu = _arr(x), _arr(mu)
    return x[mu > alfa + TOL] if estrito else x[mu >= alfa - TOL]


def intervalos(pontos: np.ndarray, passo: float) -> list[tuple[float, float]]:
    """Agrupa pontos amostrados em intervalos contínuos [ini, fim]."""
    pontos = np.sort(_arr(pontos))
    if pontos.size == 0:
        return []
    quebras = np.where(np.diff(pontos) > passo * 1.5)[0]
    inicios = np.r_[0, quebras + 1]
    fins = np.r_[quebras, pontos.size - 1]
    return [(float(pontos[i]), float(pontos[j])) for i, j in zip(inicios, fins)]


def eh_convexo(mu) -> bool:
    """Um conjunto (amostrado em x crescente) é convexo se mu(x2) >= min(mu(x1), mu(x3))
    para todo x1 < x2 < x3, o que equivale a mu não ter "vales": não cresce depois
    de ter decrescido."""
    mu = _arr(mu)
    d = np.diff(mu)
    d[np.abs(d) < 1e-12] = 0.0
    caiu = False
    for v in d:
        if v < 0:
            caiu = True
        elif v > 0 and caiu:
            return False
    return True


def cardinalidade(mu) -> float:
    """Cardinalidade escalar de um conjunto discreto: soma dos graus."""
    return float(np.sum(_arr(mu)))
