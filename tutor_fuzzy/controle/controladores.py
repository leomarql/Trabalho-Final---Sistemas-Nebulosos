"""Controladores: nebulosos (incremental, com 1 ou 2 entradas), on-off e PI."""
from __future__ import annotations

import numpy as np

from ..nucleo.exemplos import controlador_ec3
from ..nucleo.pertinencia import FuncaoPertinencia as MF
from ..nucleo.sistemas import SistemaMamdani
from ..nucleo.variaveis import Antecedente as A
from ..nucleo.variaveis import Regra, Termo, VariavelLinguistica

TERMOS_E = ["N", "Z", "P"]
TERMOS_DU = ["FR", "FD", "M", "AD", "AR"]
NOMES_DU = {"FR": "fechar rápido", "FD": "fechar devagar", "M": "manter",
            "AD": "abrir devagar", "AR": "abrir rápido"}

# Tabela de regras padrão (linha: erro, coluna: variação do erro)
TABELA_PADRAO = {
    ("N", "N"): "FR", ("N", "Z"): "FD", ("N", "P"): "M",
    ("Z", "N"): "FD", ("Z", "Z"): "M", ("Z", "P"): "AD",
    ("P", "N"): "M", ("P", "Z"): "AD", ("P", "P"): "AR",
}


def _tres_termos(nome, largura=1.0):
    """N, Z, P em [-1, 1]; `largura` controla a abertura do termo Z."""
    w = float(np.clip(largura, 0.1, 1.0))
    return VariavelLinguistica(nome, -1, 1, [
        Termo("N", MF("trapmf", [-1, -1, -w, 0])),
        Termo("Z", MF("trimf", [-w, 0, w])),
        Termo("P", MF("trapmf", [0, w, 1, 1]))])


def flc_pd(tabela: dict | None = None, largura_z: float = 1.0, **cfg) -> SistemaMamdani:
    """Controlador nebuloso de 2 entradas (erro e variação do erro), saída = variação
    da ação de controle normalizada em [-1, 1]. 9 regras."""
    tabela = dict(TABELA_PADRAO if tabela is None else tabela)
    erro = _tres_termos("erro", largura_z)
    derro = _tres_termos("variação do erro", largura_z)
    du = VariavelLinguistica("variação da ação", -1, 1, [
        Termo("FR", MF("trimf", [-1, -1, -0.5])),
        Termo("FD", MF("trimf", [-1, -0.5, 0])),
        Termo("M", MF("trimf", [-0.5, 0, 0.5])),
        Termo("AD", MF("trimf", [0, 0.5, 1])),
        Termo("AR", MF("trimf", [0.5, 1, 1]))])
    regras = [Regra([A("erro", e), A("variação do erro", de)], tabela[(e, de)])
              for e in TERMOS_E for de in TERMOS_E]
    return SistemaMamdani("Controlador nebuloso PD incremental", [erro, derro], du, regras,
                          n_pontos=201, **cfg)


class ControladorNebuloso:
    """u(k) = sat(u(k-1) + ks·FLC(ke·e(k), kd·Δe(k)))   (tipo integral / incremental)
    ou     u(k) = sat(ks·FLC(ke·e(k)))                      (tipo P, só 1 entrada)."""

    def __init__(self, flc: SistemaMamdani, ke: float, ks: float, kd: float = 0.0,
                 incremental: bool = True, nome: str = "Nebuloso"):
        self.flc, self.ke, self.ks, self.kd = flc, ke, ks, kd
        self.incremental, self.nome = incremental, nome
        self.n_entradas = len(flc.entradas)
        self.ultimo = None

    def reinicia(self, u0=0.0):
        self.u, self.e_ant = u0, 0.0

    def __call__(self, e: float, u_min: float, u_max: float) -> float:
        en = float(np.clip(self.ke * e, -1, 1))
        valores = {self.flc.entradas[0].nome: en}
        if self.n_entradas == 2:
            valores[self.flc.entradas[1].nome] = float(np.clip(self.kd * (e - self.e_ant), -1, 1))
        res = self.flc.inferir(valores)
        self.ultimo = res
        self.e_ant = e
        if self.incremental:
            self.u = float(np.clip(self.u + self.ks * res.saida, u_min, u_max))
        else:
            self.u = float(np.clip(self.ks * res.saida, u_min, u_max))
        return self.u


class ControladorOnOff:
    def __init__(self, histerese: float = 0.0, nome: str = "Liga-desliga"):
        self.h, self.nome, self.ultimo = histerese, nome, None

    def reinicia(self, u0=0.0):
        self.u = u0

    def __call__(self, e, u_min, u_max):
        if e > self.h:
            self.u = u_max
        elif e < -self.h:
            self.u = u_min
        return self.u


class ControladorPI:
    """PI discreto na forma incremental (velocidade), com saturação."""

    def __init__(self, kp: float, ki: float, nome: str = "PI clássico"):
        self.kp, self.ki, self.nome, self.ultimo = kp, ki, nome, None

    def reinicia(self, u0=0.0):
        self.u, self.e_ant = u0, 0.0

    def __call__(self, e, u_min, u_max):
        self.u = float(np.clip(self.u + self.kp * (e - self.e_ant) + self.ki * e, u_min, u_max))
        self.e_ant = e
        return self.u


def nebuloso_tanque(ke=2.0, kd=10.0, ks=0.4, tabela=None, largura_z=1.0):
    """Controlador PD nebuloso incremental com ganhos ajustados para o tanque."""
    return ControladorNebuloso(flc_pd(tabela, largura_z), ke, ks, kd, nome="Nebuloso PD")


def nebuloso_ec3(ke=0.1, ks=0.1, incremental=True):
    """Controlador do EC3 (1 entrada, 7 termos)."""
    return ControladorNebuloso(controlador_ec3(), ke, ks, incremental=incremental,
                               nome="Nebuloso do EC3 " + ("(integral)" if incremental else "(P)"))
