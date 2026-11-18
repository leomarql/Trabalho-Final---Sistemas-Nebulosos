"""Checkpoints do simulador de controle."""
import numpy as np
import pytest

from tutor_fuzzy.controle import controladores as c
from tutor_fuzzy.controle import plantas
from tutor_fuzzy.controle.simulacao import Simulacao, degraus, indices, simular

REF_EC3 = degraus([5, -4, 3, -2, 1], 80)[2:]  # o EC3 começa o laço em k = 2


@pytest.mark.parametrize("ke, ks, incremental, iae_ec3", [
    (0.1, 0.1, True, 188.627),    # a) nebuloso integral
    (0.5, 0.3, False, 375.232),   # b) P-nebuloso
    (0.5, 0.5, False, 571.390),   # b) P-nebuloso com ganho alto
])
def test_reproduz_o_iae_do_ec3(ke, ks, incremental, iae_ec3):
    """Valores de ec3/resultados/parte2_resultados.json (IAE = soma de |e| de k = 2 a 399)."""
    sim = simular(plantas.ProcessoEC3(), c.nebuloso_ec3(ke, ks, incremental), REF_EC3, u0=0.0)
    assert np.sum(np.abs(sim.e)) == pytest.approx(iae_ec3, abs=1e-3)


@pytest.mark.parametrize("u", [0.2, 0.5, 0.8])
def test_tanque_atinge_o_equilibrio_teorico(u):
    tq = plantas.Tanque()
    tq.reinicia()
    for _ in range(2000):
        h = tq.passo(u)
    assert h == pytest.approx((tq.q_max * u / tq.c) ** 2, rel=1e-3)
    assert tq.u_equilibrio(h) == pytest.approx(u, rel=1e-3)


def test_processo_ec3_ganho_estatico():
    p = plantas.ProcessoEC3()
    p.reinicia()
    for _ in range(500):
        y = p.passo(0.3)
    assert y == pytest.approx(20 * (0.3 - 0.3 ** 3), rel=1e-6)


def test_controladores_do_tanque_seguem_a_referencia():
    ref = degraus([1.0, 2.0, 1.5, 2.5], 100)
    for ctl in [c.nebuloso_tanque(), c.ControladorPI(0.3, 0.05)]:
        ind = indices(simular(plantas.Tanque(), ctl, ref))
        assert ind["erro_regime_medio"] < 0.01
    onoff = indices(simular(plantas.Tanque(), c.ControladorOnOff(0.02), ref))
    nebuloso = indices(simular(plantas.Tanque(), c.nebuloso_tanque(), ref))
    assert onoff["variacao_total_u"] > 50 * nebuloso["variacao_total_u"]


def test_nebuloso_rejeita_vazamento():
    ref = degraus([1.0, 2.0, 1.5, 2.5], 100)
    sim = simular(plantas.Tanque(vazamento_desde=350), c.nebuloso_tanque(), ref)
    assert sim.y[-1] == pytest.approx(2.5, abs=0.01)


def test_rastro_e_mapa_de_regras():
    sim = simular(plantas.Tanque(), c.nebuloso_tanque(), degraus([1.0, 2.0], 50))
    assert sim.disparos.shape == (100, 9) and len(sim.rastros) == 100
    assert np.all((sim.disparos >= 0) & (sim.disparos <= 1))


def test_indices_em_sinal_conhecido():
    t = np.arange(10.0)
    ref = np.r_[np.zeros(1), np.ones(9)]
    y = np.array([0, 0.5, 1.2, 1.0, 1, 1, 1, 1, 1, 1])
    ind = indices(Simulacao(t, ref, y, np.zeros(10), ref - y))
    assert ind["sobressinal_max_pct"] == pytest.approx(20.0)
    assert ind["IAE"] == pytest.approx(0.5 + 0.2)
