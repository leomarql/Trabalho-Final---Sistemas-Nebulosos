"""Processos a controlar (tempo discreto)."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Planta:
    nome: str
    descricao: str
    u_min: float
    u_max: float
    y_nome: str
    u_nome: str
    dt: float = 1.0
    unidade_t: str = "k"

    def reinicia(self):
        raise NotImplementedError

    def passo(self, u: float) -> float:
        """Aplica u durante um período e devolve a nova saída."""
        raise NotImplementedError

    @property
    def y(self) -> float:
        raise NotImplementedError


@dataclass
class ProcessoEC3(Planta):
    """y(k) = 1,4y(k-1) - 0,6y(k-2) - 3u(k-1)^3 + 2u(k-1) - u(k-2)^3 + 2u(k-2)
    (processo da Parte 2 do EC3). Saturação |u| <= 0,5: em regime y = 20(u - u^3),
    e o ganho estático só é positivo para |u| < 1/sqrt(3)."""

    nome: str = "Processo do EC3"
    descricao: str = ("Processo não linear de 2ª ordem do Exercício Computacional 3. "
                      "Em regime, y = 20(u − u³).")
    u_min: float = -0.5
    u_max: float = 0.5
    y_nome: str = "y"
    u_nome: str = "u"
    _y: list = field(default_factory=lambda: [0.0, 0.0])
    _u: list = field(default_factory=lambda: [0.0, 0.0])

    def reinicia(self):
        self._y, self._u = [0.0, 0.0], [0.0, 0.0]

    def passo(self, u):
        """`u` é u(k-1), a ação calculada no instante anterior; devolve y(k)."""
        y1, y2 = self._y
        u1, u2 = float(u), self._u[0]
        y = 1.4 * y1 - 0.6 * y2 - 3 * u1 ** 3 + 2 * u1 - u2 ** 3 + 2 * u2
        self._y = [y, y1]
        self._u = [u1, u2]
        return y

    @property
    def y(self):
        return self._y[0]


@dataclass
class Tanque(Planta):
    """Tanque com saída livre:  A dh/dt = q_max·u − c·sqrt(h),  u em [0, 1] é a
    abertura da válvula de entrada. Em regime h = (q_max·u / c)²."""

    nome: str = "Tanque de nível"
    descricao: str = ("Tanque com saída livre pelo fundo. A entrada é a abertura da válvula "
                      "(0 a 1) e a saída é o nível de água em metros.")
    u_min: float = 0.0
    u_max: float = 1.0
    y_nome: str = "nível (m)"
    u_nome: str = "abertura da válvula"
    dt: float = 0.5
    unidade_t: str = "s"
    area: float = 1.0
    q_max: float = 1.0
    c: float = 0.5
    h0: float = 1.0
    vazamento_desde: int | None = None  # passo a partir do qual há um vazamento extra
    vazamento: float = 0.15             # vazão extra (m³/s) do vazamento
    _h: float = 1.0
    _u: float = 0.0
    _k: int = 0

    def reinicia(self):
        self._h, self._u, self._k = self.h0, 0.0, 0

    def passo(self, u):
        # u é mantido constante durante o período (segurador de ordem zero);
        # integra com 10 subpassos de Euler
        u = float(u)
        extra = (self.vazamento if self.vazamento_desde is not None
                 and self._k >= self.vazamento_desde else 0.0)
        h, sub = self._h, self.dt / 10
        for _ in range(10):
            h = max(0.0, h + sub * (self.q_max * u - self.c * np.sqrt(h) - extra) / self.area)
        self._h, self._u, self._k = h, u, self._k + 1
        return h

    @property
    def y(self):
        return self._h

    def u_equilibrio(self, h):
        return self.c * np.sqrt(h) / self.q_max
