"""As explicações offline só podem citar números calculados pelo núcleo, e o
verificador precisa pegar números inventados."""
import pytest

from tutor_fuzzy.explicacao import (explicar_mamdani, explicar_pertinencia, explicar_sugeno,
                                    numeros_sem_respaldo)
from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.explicacao.verificacao import numeros_no_texto
from tutor_fuzzy.nucleo import exemplos as ex
from tutor_fuzzy.nucleo.serializacao import sistema_para_dict

CASOS_MAMDANI = [
    (ex.gorjeta, {"comida": 6.5, "serviço": 9.8}),
    (ex.climatizacao, {"temperatura": 27, "umidade": 60}),
    (ex.climatizacao, {"temperatura": 12, "umidade": 90}),
    (ex.controlador_ec3, {"erro": -0.42}),
]


def test_formato_brasileiro():
    assert num(0.96) == "0,96" and num(19.867) == "19,87" and num(5.0) == "5" and num(-0.001) == "0"


@pytest.mark.parametrize("fab, valores", CASOS_MAMDANI)
@pytest.mark.parametrize("nivel", ["iniciante", "avançado"])
def test_explicacao_mamdani_so_cita_numeros_calculados(fab, valores, nivel):
    s = fab()
    d = s.inferir(valores).para_dict()
    texto = "\n".join(explicar_mamdani(d, nivel).values())
    assert numeros_sem_respaldo(texto, d, sistema_para_dict(s)) == []
    assert num(d["defuzzificacao"]["saida"]) in texto


@pytest.mark.parametrize("fab, valores", [(ex.sugeno_didatico, {"x": 5}),
                                          (ex.climatizacao_sugeno, {"temperatura": 27, "umidade": 60})])
def test_explicacao_sugeno_so_cita_numeros_calculados(fab, valores):
    s = fab()
    d = s.inferir(valores).para_dict()
    texto = "\n".join(explicar_sugeno(d).values())
    assert numeros_sem_respaldo(texto, d, sistema_para_dict(s)) == []
    assert num(d["saida"]) in texto


def test_verificador_pega_numero_inventado():
    s = ex.gorjeta()
    d = s.inferir({"comida": 6.5, "serviço": 9.8}).para_dict()
    ok = "A regra 3 disparou com grau 0,96 e a gorjeta ficou em 19,87 %."
    assert numeros_sem_respaldo(ok, d) == []
    ruim = "A regra 3 disparou com grau 0,97 e a gorjeta ficou em 21,3 %."
    assert numeros_sem_respaldo(ruim, d) == ["0,97", "21,3"]


def test_leitura_de_numeros():
    nums = [(n.texto, n.valor, n.casas) for n in numeros_no_texto("R3 vale 0,96; x=-2.5 e 25%")]
    assert nums == [("0,96", 0.96, 2), ("-2.5", -2.5, 1), ("25", 25.0, 0)]


def test_explicacao_de_pertinencia():
    t = explicar_pertinencia("trimf", [3, 4, 5], 3.5, 0.5)
    assert "0,5" in t and "subida" in t
