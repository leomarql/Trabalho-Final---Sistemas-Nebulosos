"""O app publicado no Streamlit Cloud lê a chave do Gemini dos Secrets, nunca do código."""
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent


def test_secrets_liga_o_gemini_sozinho(monkeypatch):
    from tutor_fuzzy.llm import provedores
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(provedores.ProvedorGemini, "modelos_disponiveis", lambda self, client=None: [])
    at = AppTest.from_file("../app.py", default_timeout=60)
    at.secrets["GEMINI_API_KEY"] = "chave-de-teste"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.selectbox(key="ia_provedor").value == "gemini"
    # a chave não aparece na tela, e o aviso de "sem chave" não é mostrado
    assert at.text_input(key="ia_chave_gemini").value == ""
    assert not any("Sem chave" in w.value for w in at.warning)


@pytest.mark.skipif((RAIZ / ".streamlit" / "secrets.toml").exists(),
                    reason="há um secrets.toml local com chave")
def test_sem_secrets_abre_offline(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    assert at.selectbox(key="ia_provedor").value == "offline"


def test_nenhuma_chave_no_repositorio():
    padrao = re.compile(r"AIza[0-9A-Za-z_\-]{30,}|sk-ant-[0-9A-Za-z_\-]{20,}|sk-[0-9A-Za-z]{32,}")
    for arq in RAIZ.rglob("*"):
        if arq.is_file() and ".git" not in arq.parts and ".venv" not in arq.parts \
                and arq.suffix in {".py", ".toml", ".md", ".txt", ".exemplo", ".json", ".yml", ".yaml"}:
            assert not padrao.search(arq.read_text(encoding="utf-8", errors="ignore")), arq
    ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert ".streamlit/secrets.toml" in ignorados


def test_requirements_fixos():
    linhas = [l.split("#")[0].strip() for l in (RAIZ / "requirements.txt").read_text().splitlines()]
    pacotes = [l for l in linhas if l]
    assert pacotes and all("==" in p for p in pacotes), pacotes
