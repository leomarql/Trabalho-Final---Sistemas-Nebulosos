"""Variáveis linguísticas, termos e regras SE-ENTÃO."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .pertinencia import FuncaoPertinencia


@dataclass
class Termo:
    nome: str
    mf: FuncaoPertinencia

    def para_dict(self) -> dict:
        return {"nome": self.nome, **self.mf.para_dict()}


@dataclass
class VariavelLinguistica:
    nome: str
    minimo: float
    maximo: float
    termos: list[Termo]
    unidade: str = ""

    def __post_init__(self):
        if not self.minimo < self.maximo:
            raise ValueError(f"{self.nome}: o universo exige mínimo < máximo")
        nomes = [t.nome for t in self.termos]
        if len(set(nomes)) != len(nomes):
            raise ValueError(f"{self.nome}: termos repetidos em {nomes}")
        if not self.termos:
            raise ValueError(f"{self.nome}: a variável precisa de pelo menos um termo")

    def universo(self, n: int = 1001) -> np.ndarray:
        return np.linspace(self.minimo, self.maximo, n)

    def termo(self, nome: str) -> Termo:
        for t in self.termos:
            if t.nome == nome:
                return t
        raise KeyError(f"{self.nome} não tem o termo {nome!r}. Termos: {[t.nome for t in self.termos]}")

    def fuzzificar(self, valor: float) -> dict[str, float]:
        return {t.nome: t.mf.grau(valor) for t in self.termos}

    def para_dict(self) -> dict:
        return {"nome": self.nome, "minimo": self.minimo, "maximo": self.maximo,
                "unidade": self.unidade, "termos": [t.para_dict() for t in self.termos]}


@dataclass
class Antecedente:
    variavel: str
    termo: str
    negado: bool = False

    def texto(self) -> str:
        return f"{self.variavel} {'NÃO ' if self.negado else ''}é {self.termo}"


def _g(v: float) -> str:
    return f"{v:g}".replace(".", ",")


@dataclass
class Regra:
    """Regra SE-ENTÃO.

    Mamdani: `consequente` é o nome de um termo da variável de saída.
    Sugeno: `consequente` é um dicionário de coeficientes
    {"const": r, "<entrada>": p, ...}, isto é, z = r + sum p_j x_j.
    """

    antecedentes: list[Antecedente]
    consequente: str | dict
    conector: str = "e"  # "e" (t-norma) ou "ou" (s-norma)
    peso: float = 1.0

    def __post_init__(self):
        if self.conector not in ("e", "ou"):
            raise ValueError("conector deve ser 'e' ou 'ou'")
        if not self.antecedentes:
            raise ValueError("a regra precisa de pelo menos um antecedente")
        if not 0.0 <= self.peso <= 1.0:
            raise ValueError("o peso da regra deve estar em [0, 1]")

    def texto_antecedente(self) -> str:
        sep = " E " if self.conector == "e" else " OU "
        return "SE " + sep.join(a.texto() for a in self.antecedentes)

    def texto(self, saida: str = "saída") -> str:
        if isinstance(self.consequente, dict):
            termos = []
            for k, v in self.consequente.items():
                if k != "const" and v != 0:
                    termos.append(f"{_g(v)}·{k}")
            c = self.consequente.get("const", 0.0)
            if c != 0 or not termos:
                termos.append(_g(c))
            cons = f"{saida} = " + " + ".join(termos).replace("+ -", "- ")
        else:
            cons = f"{saida} é {self.consequente}"
        return f"{self.texto_antecedente()} ENTÃO {cons}"


def grau_antecedente(regra: Regra, fuzz: dict[str, dict[str, float]], t, s):
    """Devolve (lista de graus de cada antecedente, grau combinado)."""
    graus = []
    for a in regra.antecedentes:
        g = fuzz[a.variavel][a.termo]
        if a.negado:
            g = 1.0 - g
        graus.append(float(g))
    op = t if regra.conector == "e" else s
    acc = graus[0]
    for g in graus[1:]:
        acc = float(op(acc, g))
    return graus, acc


@dataclass
class AtivacaoRegra:
    indice: int
    texto: str
    graus_antecedentes: list[dict]  # [{"variavel", "termo", "negado", "grau"}]
    operador: str                   # nome do operador que combinou os graus
    grau_antecedente: float
    peso: float
    grau_disparo: float             # grau_antecedente * peso
    extra: dict = field(default_factory=dict)

    def para_dict(self, casas: int = 4) -> dict:
        r = lambda v: round(float(v), casas)
        d = {"regra": self.indice, "texto": self.texto, "operador": self.operador,
             "graus_antecedentes": [{**g, "grau": r(g["grau"])} for g in self.graus_antecedentes],
             "grau_antecedente": r(self.grau_antecedente), "peso": r(self.peso),
             "grau_disparo": r(self.grau_disparo)}
        for k, v in self.extra.items():
            d[k] = r(v) if isinstance(v, (int, float)) else v
        return d
