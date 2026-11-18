"""Laço de simulação e índices de desempenho."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Simulacao:
    t: np.ndarray
    ref: np.ndarray
    y: np.ndarray
    u: np.ndarray
    e: np.ndarray
    disparos: np.ndarray | None = None  # (n_passos, n_regras) graus de disparo do FLC
    rastros: list = field(default_factory=list)  # ResultadoMamdani.para_dict() por instante
    nome_controlador: str = ""


def degraus(valores, duracao: int) -> np.ndarray:
    return np.repeat(np.asarray(valores, dtype=float), duracao)


def simular(planta, controlador, ref: np.ndarray, u0: float | None = None,
            guardar_rastro: bool = True, perturbacao: np.ndarray | None = None) -> Simulacao:
    planta.reinicia()
    n = len(ref)
    if u0 is None:
        u0 = planta.u_equilibrio(planta.y) if hasattr(planta, "u_equilibrio") else 0.0
    controlador.reinicia(u0)
    y, u, e = np.zeros(n), np.zeros(n), np.zeros(n)
    disparos, rastros = [], []
    u_atual = u0
    for k in range(n):
        y[k] = planta.passo(u_atual)
        if perturbacao is not None:
            y[k] += perturbacao[k]
        e[k] = ref[k] - y[k]
        if not np.isfinite(y[k]):
            y[k:] = np.nan
            break
        u_atual = controlador(e[k], planta.u_min, planta.u_max)
        u[k] = u_atual
        res = getattr(controlador, "ultimo", None)
        if res is not None:
            disparos.append([a.grau_disparo for a in res.ativacoes])
            if guardar_rastro:
                rastros.append(res.para_dict(3))
    t = np.arange(n) * planta.dt
    return Simulacao(t, np.asarray(ref, float), y, u, e,
                     np.array(disparos) if disparos else None, rastros, controlador.nome)


def indices(sim: Simulacao, tol: float = 0.02) -> dict:
    """IAE, ISE, sobressinal máximo (%), erro em regime e esforço de controle."""
    e, y, ref, u = sim.e, sim.y, sim.ref, sim.u
    if not np.all(np.isfinite(y)):
        return {"instavel": True}
    dt = sim.t[1] - sim.t[0] if len(sim.t) > 1 else 1.0
    # divide em trechos de referência constante
    quebras = np.r_[0, np.where(np.diff(ref) != 0)[0] + 1, len(ref)]
    sobres, regimes, acomod = [], [], []
    y_ini = y[0]
    for a, b in zip(quebras[:-1], quebras[1:]):
        r, trecho = ref[a], y[a:b]
        y0 = y[a - 1] if a > 0 else y_ini
        amp = r - y0
        if abs(amp) > 1e-9:
            pico = np.max((trecho - r) * np.sign(amp))
            sobres.append(max(0.0, 100 * pico / abs(amp)))
            fora = np.where(np.abs(trecho - r) > tol * abs(amp))[0]
            acomod.append(float((fora[-1] + 1) * dt) if fora.size else 0.0)
        cauda = max(1, (b - a) // 8)
        regimes.append(float(np.mean(np.abs(e[b - cauda:b]))))
    return {
        "instavel": False,
        "IAE": float(np.sum(np.abs(e)) * dt),
        "ISE": float(np.sum(e ** 2) * dt),
        "sobressinal_max_pct": float(max(sobres)) if sobres else 0.0,
        "tempo_acomodacao_max": float(max(acomod)) if acomod else 0.0,
        "erro_regime_medio": float(np.mean(regimes)),
        "variacao_total_u": float(np.sum(np.abs(np.diff(u)))),
    }
