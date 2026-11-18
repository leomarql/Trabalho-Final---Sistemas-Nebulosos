"""Testes de fumaça da interface: cada página roda sem exceção em todos os exemplos."""
import pytest
from streamlit.testing.v1 import AppTest

PAGINAS = ["../app.py", "../paginas/conjuntos.py", "../paginas/inferencia.py", "../paginas/controle.py"]


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_abre(pagina):
    at = AppTest.from_file(pagina, default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("modelo, exemplos", [
    ("Mamdani", ["Gorjeta", "Climatização", "Controlador do EC3"]),
    ("Sugeno", ["Climatização (Sugeno)", "Sugeno didático"])])
def test_inferencia_em_todos_os_exemplos(modelo, exemplos):
    at = AppTest.from_file(PAGINAS[2], default_timeout=60).run()
    at.radio[0].set_value(modelo).run()
    for nome in exemplos:
        at.selectbox[0].set_value(nome).run()
        assert not at.exception, (nome, [e.value for e in at.exception])
        assert not at.error, (nome, [e.value for e in at.error])  # verificador de números


def test_simulador_nos_dois_processos():
    at = AppTest.from_file(PAGINAS[3], default_timeout=60).run()
    assert not at.exception
    at.radio[0].set_value("Processo do EC3").run()
    assert not at.exception, [e.value for e in at.exception]
    at.radio[1].set_value("P").run()
    assert not at.exception, [e.value for e in at.exception]
