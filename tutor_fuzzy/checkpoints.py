"""Checkpoints críticos que o próprio app roda na página Validação da IA.

São os casos resolvidos à mão ou tirados das fontes da disciplina, os mesmos dos testes
automáticos (`tests/`), mas sem depender do scikit-fuzzy nem do pytest, para rodarem também
na versão publicada. A comparação com o scikit-fuzzy fica só nos testes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .controle import controladores as ctl
from .controle import plantas
from .controle.simulacao import degraus, simular
from .nucleo import defuzzificacao as dz
from .nucleo import exemplos as ex
from .nucleo.pertinencia import trapmf, trimf
from .nucleo.relacoes import inferencia_mamdani_discreta


@dataclass(frozen=True)
class Checkpoint:
    nome: str
    fonte: str
    esperado: str
    calcular: Callable[[], tuple[list[float], list[float], str]]  # (obtido, esperado, texto)
    tol: float = 1e-6


@dataclass(frozen=True)
class Resultado:
    checkpoint: Checkpoint
    obtido: str
    ok: bool


def _fmt(v: float) -> str:
    return f"{round(v, 4):.6g}".replace(".", ",")


def _lista(vs) -> str:
    return "(" + "; ".join(_fmt(float(v)) for v in vs) + ")"


def _pertinencia():
    obt = [float(trimf(3.5, [3, 4, 5])), float(trapmf(8, [2, 3, 7, 9]))]
    return obt, [0.5, 0.5], f"triangular em x = 3,5: {_fmt(obt[0])}; trapezoidal em x = 8: {_fmt(obt[1])}"


def _exercicio_slides():
    r = inferencia_mamdani_discreta([([.6, .1, .4], [.3, .8]), ([.8, .3, .2], [.7, .7])], [.5, .4, .8])
    obt = list(r.graus_disparo) + list(r.conclusao)
    return obt, [.5, .5, .5, .5], f"w = {_lista(r.graus_disparo)}, B′ = {_lista(r.conclusao)}"


def _centroide_triangulo():
    y = np.linspace(0, 10, 10001)
    c = dz.centroide(y, trimf(y, [1, 2, 9]))
    return [c], [4.0], f"centroide = {_fmt(c)}"


def _gorjeta():
    r = ex.gorjeta().inferir({"comida": 6.5, "serviço": 9.8})
    w = [a.grau_disparo for a in r.ativacoes]
    return w, [0, 0.04, 0.96], f"regras = {_lista(w)}"


def _climatizacao():
    r = ex.climatizacao().inferir({"temperatura": 27, "umidade": 60})
    w = [a.grau_disparo for a in r.ativacoes]
    return w, [0, 0, 0.2, 0.2, 0, 0.5], f"regras = {_lista(w)}"


def _sugeno():
    y = ex.sugeno_didatico().inferir({"x": 5}).saida
    return [y], [5.25], f"y = {_fmt(y)}"


def _clima_sugeno():
    y = ex.climatizacao_sugeno().inferir({"temperatura": 27, "umidade": 60}).saida
    return [y], [50.2 / 0.7], f"y = {_fmt(y)}"


def _ec3():
    ref = degraus([5, -4, 3, -2, 1], 80)[2:]
    iae = float(np.sum(np.abs(simular(plantas.ProcessoEC3(), ctl.nebuloso_ec3(0.1, 0.1, True),
                                      ref, u0=0.0).e)))
    return [iae], [188.627], f"IAE = {_fmt(iae)}"


CHECKPOINTS = [
    Checkpoint("Funções triangular e trapezoidal", "Slides 'Conjuntos Nebulosos' (exemplos do MATLAB)",
               "trimf com [3 4 5] em x = 3,5 vale 0,5; trapmf com [2 3 7 9] em x = 8 vale 0,5", _pertinencia),
    Checkpoint("Exercício de inferência com conjuntos discretos", "Slides 'Relação e Inferência Nebulosa'",
               "w = (0,5; 0,5) e B′ = 0,5/y1 + 0,5/y2", _exercicio_slides),
    Checkpoint("Centroide de um triângulo", "Geometria: média dos vértices", "(1 + 2 + 9)/3 = 4",
               _centroide_triangulo, 1e-3),
    Checkpoint("Gorjeta (comida 6,5; serviço 9,8)", "Conta à mão", "regras = (0; 0,04; 0,96)", _gorjeta),
    Checkpoint("Climatização Mamdani (27 °C; 60 %)", "Conta à mão", "regras = (0; 0; 0,2; 0,2; 0; 0,5)",
               _climatizacao),
    Checkpoint("Sugeno de 1ª ordem com 2 regras (x = 5)", "Conta à mão (Jang, cap. 4)", "y = 5,25", _sugeno),
    Checkpoint("Climatização Sugeno (27 °C; 60 %)", "Conta à mão", "y = 50,2 / 0,7 = 71,71", _clima_sugeno),
    Checkpoint("Controlador nebuloso integral do EC3", "Resultado do EC3 da disciplina", "IAE = 188,627",
               _ec3, 1e-3),
]


def rodar() -> list[Resultado]:
    resultados = []
    for c in CHECKPOINTS:
        try:
            obt, esp, texto = c.calcular()
            ok = len(obt) == len(esp) and all(abs(a - b) <= c.tol for a, b in zip(obt, esp))
        except Exception as e:  # um checkpoint quebrado aparece como falha, não derruba a página
            texto, ok = f"erro: {type(e).__name__}", False
        resultados.append(Resultado(c, texto, ok))
    return resultados
