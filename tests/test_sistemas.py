"""Checkpoints dos sistemas de inferência Mamdani e Sugeno."""
import numpy as np
import pytest
import skfuzzy as fuzz
from skfuzzy import control as ctrl

from tutor_fuzzy.nucleo import exemplos as ex
from tutor_fuzzy.nucleo.pertinencia import FuncaoPertinencia as MF
from tutor_fuzzy.nucleo.sistemas import SistemaMamdani
from tutor_fuzzy.nucleo.variaveis import Antecedente, Regra, Termo, VariavelLinguistica


# --------------------------------------------------------------------------- Mamdani
def test_gorjeta_graus_calculados_a_mao():
    """comida = 6,5 e serviço = 9,8.
    comida: ruim 0, média (10-6,5)/5 = 0,7, boa (6,5-5)/5 = 0,3
    serviço: ruim 0, médio (10-9,8)/5 = 0,04, bom (9,8-5)/5 = 0,96
    R1 = max(0, 0) = 0; R2 = 0,04; R3 = max(0,96; 0,3) = 0,96"""
    r = ex.gorjeta().inferir({"comida": 6.5, "serviço": 9.8})
    assert r.fuzzificacao["comida"] == pytest.approx({"ruim": 0, "média": 0.7, "boa": 0.3})
    assert r.fuzzificacao["serviço"] == pytest.approx({"ruim": 0, "médio": 0.04, "bom": 0.96})
    assert [a.grau_disparo for a in r.ativacoes] == pytest.approx([0, 0.04, 0.96])
    # máximo do agregado = 0,96 em [24,52; 25] (alta = trimf(13,25,25) cortada em 0,96)
    assert r.agregado.max() == pytest.approx(0.96)
    assert r.todas_defuzz["som"] == pytest.approx(24.52, abs=0.03)
    assert r.todas_defuzz["lom"] == pytest.approx(25.0)
    assert r.todas_defuzz["mom"] == pytest.approx(24.76, abs=0.03)


def _gorjeta_skfuzzy(passo):
    u = np.arange(0, 10 + passo / 2, passo)
    ut = np.arange(0, 25 + passo / 2, passo)
    q = ctrl.Antecedent(u, "comida")
    s = ctrl.Antecedent(u, "servico")
    t = ctrl.Consequent(ut, "gorjeta")
    for v in (q, s):
        v["ruim"] = fuzz.trimf(u, [0, 0, 5])
        v["media"] = fuzz.trimf(u, [0, 5, 10])
        v["boa"] = fuzz.trimf(u, [5, 10, 10])
    t["baixa"] = fuzz.trimf(ut, [0, 0, 13])
    t["media"] = fuzz.trimf(ut, [0, 13, 25])
    t["alta"] = fuzz.trimf(ut, [13, 25, 25])
    regras = [ctrl.Rule(q["ruim"] | s["ruim"], t["baixa"]),
              ctrl.Rule(s["media"], t["media"]),
              ctrl.Rule(s["boa"] | q["boa"], t["alta"])]
    return ctrl.ControlSystemSimulation(ctrl.ControlSystem(regras))


@pytest.mark.parametrize("comida, servico", [(6.5, 9.8), (3, 8), (1, 1), (5, 5), (9, 2), (7.3, 4.1)])
def test_gorjeta_igual_scikit_fuzzy(comida, servico):
    sim = _gorjeta_skfuzzy(0.01)
    sim.input["comida"] = comida
    sim.input["servico"] = servico
    sim.compute()
    nosso = ex.gorjeta(n_pontos=2501).inferir({"comida": comida, "serviço": servico}).saida
    assert nosso == pytest.approx(sim.output["gorjeta"], abs=0.02)


def test_climatizacao_a_mao():
    """T = 27 °C: agradável (28-27)/5 = 0,2; quente (27-24)/6 = 0,5.
    U = 60 %: normal (70-60)/20 = 0,5; úmida (60-50)/20 = 0,5; seca 0.
    R3 = min(0,2; 0,5) = 0,2; R4 = 0,2; R6 = min(0,5; 1-0) = 0,5; as demais 0."""
    r = ex.climatizacao().inferir({"temperatura": 27, "umidade": 60})
    assert [a.grau_disparo for a in r.ativacoes] == pytest.approx([0, 0, 0.2, 0.2, 0, 0.5])
    assert r.agregado.max() == pytest.approx(0.5)


def test_produto_e_larsen_mudam_os_graus():
    r = ex.climatizacao(e="produto", implicacao="produto").inferir({"temperatura": 27, "umidade": 60})
    assert [a.grau_disparo for a in r.ativacoes] == pytest.approx([0, 0, 0.1, 0.1, 0, 0.5])
    # Larsen escala o consequente: a altura de 'alta' vira 0,5 * 1 = 0,5
    assert r.implicados[5].max() == pytest.approx(0.5)


def test_regra_unica_totalmente_ativa_da_o_centroide_do_consequente():
    x = VariavelLinguistica("x", 0, 1, [Termo("a", MF("trimf", [0, 0.5, 1]))])
    y = VariavelLinguistica("y", 0, 10, [Termo("b", MF("trimf", [1, 2, 9]))])
    s = SistemaMamdani("t", [x], y, [Regra([Antecedente("x", "a")], "b")], n_pontos=10001)
    assert s(x=0.5) == pytest.approx(4.0, abs=1e-3)


def test_gorjeta_so_r2_ativa_da_o_centroide_do_triangulo():
    # comida = serviço = 5: só R2 dispara, com grau 1 -> centroide de trimf(0,13,25) = 38/3
    r = ex.gorjeta().inferir({"comida": 5, "serviço": 5})
    assert [a.grau_disparo for a in r.ativacoes] == pytest.approx([0, 1, 0])
    assert r.saida == pytest.approx(38 / 3, abs=1e-3)


def test_sem_regra_ativa_usa_o_meio_do_universo():
    x = VariavelLinguistica("x", 0, 10, [Termo("a", MF("trimf", [0, 1, 2]))])
    y = VariavelLinguistica("y", 0, 10, [Termo("b", MF("trimf", [1, 2, 9]))])
    r = SistemaMamdani("t", [x], y, [Regra([Antecedente("x", "a")], "b")]).inferir({"x": 8})
    assert r.saida == 5 and r.avisos


def _ec3_original(e, n_pontos=401):
    """Cópia do ControladorNebuloso de ec3/codigo/parte2_controle.py."""
    def trimf(x, a, b, c):
        with np.errstate(divide="ignore", invalid="ignore"):
            esq = np.where(b > a, (x - a) / (b - a), 1.0)
            dir_ = np.where(c > b, (c - x) / (c - b), 1.0)
        return np.clip(np.minimum(esq, dir_), 0, 1)
    centros = np.linspace(-1, 1, 7)
    d = centros[1] - centros[0]
    y = np.linspace(-1, 1, n_pontos)
    mf_saida = np.array([trimf(y, c - d, c, c + d) for c in centros])
    e = np.clip(e, -1, 1)
    mu = np.array([trimf(np.atleast_1d(e), c - d, c, c + d)[0] for c in centros])
    if e <= centros[0]:
        mu[0] = 1.0
    if e >= centros[-1]:
        mu[-1] = 1.0
    agreg = np.max(np.minimum(mu[:, None], mf_saida), axis=0)
    return float(np.sum(agreg * y) / (np.sum(agreg) + 1e-12))


def test_reproduz_o_controlador_do_ec3():
    s = ex.controlador_ec3()
    for e in np.linspace(-1, 1, 41):
        assert s(erro=e) == pytest.approx(_ec3_original(e), abs=1e-9)


def test_superficie_de_controle():
    xs, ys, z = ex.climatizacao().superficie("temperatura", "umidade", n=5)
    assert z.shape == (5, 5) and np.all((z >= 0) & (z <= 100))
    xs, curva = ex.controlador_ec3().superficie("erro", n=11)
    assert np.all(np.diff(curva) >= -1e-9)  # curva de controle monótona
    assert curva[5] == pytest.approx(0.0, abs=1e-9)


def test_regras_invalidas_sao_rejeitadas():
    x = VariavelLinguistica("x", 0, 1, [Termo("a", MF("trimf", [0, 0.5, 1]))])
    with pytest.raises(KeyError):
        SistemaMamdani("t", [x], x, [Regra([Antecedente("x", "inexistente")], "a")])
    with pytest.raises(ValueError):
        SistemaMamdani("t", [x], x, [Regra([Antecedente("z", "a")], "a")])


# --------------------------------------------------------------------------- Sugeno
def test_sugeno_didatico_a_mao():
    """x = 5: pequeno (6-5)/4 = 0,25 e grande (5-4)/4 = 0,25;
    z1 = 0,5*5 + 1 = 3,5; z2 = 2*5 - 3 = 7; y = (0,25*3,5 + 0,25*7)/0,5 = 5,25"""
    s = ex.sugeno_didatico()
    r = s.inferir({"x": 5})
    assert [a.extra["z"] for a in r.ativacoes] == pytest.approx([3.5, 7])
    assert [a.extra["w_normalizado"] for a in r.ativacoes] == pytest.approx([0.5, 0.5])
    assert r.saida == pytest.approx(5.25)
    assert s(x=1) == pytest.approx(1.5)   # só 'pequeno' ativa
    assert s(x=9) == pytest.approx(15.0)  # só 'grande' ativa
    assert s.ordem == 1


def test_climatizacao_sugeno_a_mao():
    """E = produto. w3 = 0,2*0,5 = 0,1; w4 = 0,1; w6 = 0,5*1 = 0,5.
    z3 = -40 + 3*27 = 41; z4 = -30 + 81 + 30 = 81; z6 = 10 + 54 + 12 = 76.
    y = (0,1*41 + 0,1*81 + 0,5*76) / 0,7 = 50,2/0,7 = 71,714..."""
    r = ex.climatizacao_sugeno().inferir({"temperatura": 27, "umidade": 60})
    assert [a.grau_disparo for a in r.ativacoes] == pytest.approx([0, 0, 0.1, 0.1, 0, 0.5])
    assert r.saida == pytest.approx(50.2 / 0.7)


def test_sugeno_sem_regra_ativa():
    x = VariavelLinguistica("x", 0, 10, [Termo("a", MF("trimf", [0, 1, 2]))])
    from tutor_fuzzy.nucleo.sistemas import SistemaSugeno
    s = SistemaSugeno("t", [x], [Regra([Antecedente("x", "a")], {"const": 1})])
    r = s.inferir({"x": 8})
    assert np.isnan(r.saida) and r.avisos
    assert r.para_dict()["saida"] is None
