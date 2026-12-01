"""Camada de LLM: modo offline, prompts e fábrica de provedores (sem chamadas de rede)."""
import pytest

from tutor_fuzzy.explicacao import numeros_sem_respaldo
from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.conhecimento import BASE, buscar
from tutor_fuzzy.llm.provedores import ProvedorClaude, ProvedorOffline, criar
from tutor_fuzzy.nucleo import exemplos as ex


@pytest.mark.parametrize("pergunta, titulo", [
    ("o que é uma t-norma?", "t-normas (interseção)"),
    ("qual a diferença entre mamdani e sugeno", "Mamdani x Sugeno"),
    ("como funciona o centroide", "Defuzzificação"),
    ("o que é alfa-corte", "Suporte, núcleo, altura e α-corte"),
    ("fuzzy é probabilidade?", "Nebuloso x probabilidade"),
    ("o que é um controlador PD nebuloso", "Controle nebuloso"),
])
def test_busca_na_base(pergunta, titulo):
    assert buscar(pergunta)[0].titulo == titulo


def test_offline_responde_sem_rede():
    p = ProvedorOffline()
    txt = p.texto("", [{"role": "user", "content": "O que é uma s-norma?"}])
    assert "s-norma" in txt and "Fonte" in txt
    assert "Não encontrei" in p.texto("", [{"role": "user", "content": "receita de bolo"}])


def test_base_nao_tem_verbete_vazio():
    for v in BASE:
        assert v.titulo and v.texto and v.fonte and v.palavras


def test_prompt_de_explicacao_leva_o_calculo():
    d = ex.gorjeta().inferir({"comida": 6.5, "serviço": 9.8}).para_dict()
    p = prompts.pedido_explicacao(d)
    assert "<calculo>" in p and "0.96" in p and "Gorjeta" in p
    assert "somente os números" in prompts.sistema("avançado")


def test_verificador_aceita_numeros_do_material():
    v = buscar("aplicações reais")[0]
    assert numeros_sem_respaldo("O metrô de Sendai usa controle nebuloso desde 1987.", [v.texto]) == []
    assert numeros_sem_respaldo("O metrô de Sendai usa controle nebuloso desde 1985.", [v.texto]) == ["1985"]


def test_fabrica_de_provedores():
    assert isinstance(criar("offline"), ProvedorOffline)
    c = criar("claude", chave="x", modelo="claude-opus-5-5")
    assert isinstance(c, ProvedorClaude) and c.modelo == "claude-opus-5-5"
    with pytest.raises(ValueError):
        criar("inexistente")


def test_offline_ignora_o_material_anexado():
    from tutor_fuzzy.llm.conhecimento import buscar as b
    q = "Qual a diferença entre Mamdani e Sugeno?"
    msg = prompts.pergunta_com_contexto(q, b(q), None)
    assert ProvedorOffline().texto("", [{"role": "user", "content": msg}]).startswith("**Mamdani x Sugeno**")


# --------------------------------------------------------------------------- Gemini sem rede
class _Erro404(Exception):
    code = 404

    def __str__(self):
        return "404 NOT_FOUND. models/x is not found for API version v1beta"


class _Erro429(Exception):
    code = 429


class _Parte:
    def __init__(self, text):
        self.text = text


class _Modelo:
    def __init__(self, name, acoes=("generateContent",)):
        self.name, self.supported_actions = name, list(acoes)


class _Erro503(Exception):
    code = 503

    def __str__(self):
        return "503 UNAVAILABLE. {'error': {'code': 503, 'message': 'high demand'}}"


class _ClienteFalso:
    """Imita client.models do google-genai: só os modelos em `existem` respondem, e
    `falhas[modelo]` é a fila de erros que esse modelo levanta antes de responder."""

    def __init__(self, existem, erro=None, falhas=None):
        self.existem, self.erro, self.pedidos = set(existem), erro, []
        self.falhas = {m: list(v) for m, v in (falhas or {}).items()}
        self.models = self

    def generate_content_stream(self, model, contents, config):
        self.pedidos.append(model)
        if self.erro:
            raise self.erro
        if self.falhas.get(model):
            raise self.falhas[model].pop(0)
        if model not in self.existem:
            raise _Erro404()
        yield _Parte("Olá ")
        yield _Parte(f"do {model}")

    def list(self):
        return [_Modelo("models/" + m) for m in sorted(self.existem)] + [
            _Modelo("models/text-embedding-004", ("embedContent",))]


def _gemini(monkeypatch, cliente, esperas=None, **kw):
    from tutor_fuzzy.llm.provedores import ProvedorGemini
    p = ProvedorGemini(chave="falsa", espera=(esperas.append if esperas is not None else lambda s: None), **kw)
    monkeypatch.setattr(p, "_cliente", lambda: cliente)
    return p


def test_gemini_padrao_e_modelo_gratuito_atual():
    from tutor_fuzzy.llm.provedores import MODELOS_GEMINI, MODELOS_PADRAO
    assert MODELOS_PADRAO["gemini"] == MODELOS_GEMINI[0] == "gemini-3.8-flash"
    assert not any("2.5" in m or "latest" in m for m in MODELOS_GEMINI)


def test_gemini_usa_modelo_reserva_quando_o_pedido_nao_existe(monkeypatch):
    cli = _ClienteFalso({"gemini-3.6-flash"})
    p = _gemini(monkeypatch, cli, modelo="gemini-flash-latest")
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.6-flash"
    assert cli.pedidos == ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash"]
    assert p.modelo_usado == "gemini-3.6-flash"


def test_gemini_lista_modelos_da_chave_quando_nenhum_existe(monkeypatch):
    from tutor_fuzzy.llm.provedores import ErroProvedor
    cli = _ClienteFalso(set())
    cli.existem_lista = {"gemini-9-pro"}
    cli.list = lambda: [_Modelo("models/gemini-9-pro")]
    p = _gemini(monkeypatch, cli, modelo="gemini-x")
    with pytest.raises(ErroProvedor) as e:
        p.texto("s", [{"role": "user", "content": "oi"}])
    msg = str(e.value)
    assert "gemini-9-pro" in msg and "campo Modelo" in msg
    assert msg.count("gemini-x") == 1  # não manda usar o mesmo nome que falhou


def test_gemini_repete_com_espera_quando_o_servidor_esta_sobrecarregado(monkeypatch):
    esperas = []
    cli = _ClienteFalso({"gemini-3.8-flash"}, falhas={"gemini-3.8-flash": [_Erro503(), _Erro503()]})
    p = _gemini(monkeypatch, cli, esperas)
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.8-flash"
    assert cli.pedidos == ["gemini-3.8-flash"] * 3 and esperas == [1.0, 2.0]


def test_gemini_troca_de_modelo_quando_um_continua_sobrecarregado(monkeypatch):
    esperas = []
    cli = _ClienteFalso({"gemini-3.8-flash", "gemini-3.6-flash"},
                        falhas={"gemini-3.8-flash": [_Erro503()] * 3})
    p = _gemini(monkeypatch, cli, esperas)
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.6-flash"
    assert cli.pedidos == ["gemini-3.8-flash"] * 3 + ["gemini-3.6-flash"]
    assert p.modelo_usado == "gemini-3.6-flash"


def test_gemini_troca_de_modelo_no_limite_gratuito_sem_esperar(monkeypatch):
    esperas = []
    cli = _ClienteFalso({"gemini-3.8-flash", "gemini-3.6-flash"},
                        falhas={"gemini-3.8-flash": [_Erro429("429 RESOURCE_EXHAUSTED")]})
    p = _gemini(monkeypatch, cli, esperas)
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.6-flash"
    assert esperas == []


def test_gemini_falha_de_rede_conta_como_instavel(monkeypatch):
    cli = _ClienteFalso({"gemini-3.8-flash"},
                        falhas={"gemini-3.8-flash": [ConnectionError("conexão recusada")]})
    p = _gemini(monkeypatch, cli, [])
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.8-flash"


def test_gemini_aviso_em_portugues_quando_tudo_falha(monkeypatch):
    from tutor_fuzzy.llm.provedores import MODELOS_GEMINI, ErroProvedor
    cli = _ClienteFalso(set(MODELOS_GEMINI), erro=_Erro503())
    p = _gemini(monkeypatch, cli, [])
    with pytest.raises(ErroProvedor) as e:
        p.texto("s", [{"role": "user", "content": "oi"}])
    msg = str(e.value)
    assert "sobrecarregados" in msg and "{" not in msg and "UNAVAILABLE" not in msg
    assert len(cli.pedidos) == 3 * len(MODELOS_GEMINI)
    cli = _ClienteFalso(set(MODELOS_GEMINI), erro=_Erro429("429 RESOURCE_EXHAUSTED"))
    with pytest.raises(ErroProvedor, match="limite gratuito"):
        _gemini(monkeypatch, cli, []).texto("s", [{"role": "user", "content": "oi"}])


def test_gemini_chave_invalida_para_na_hora(monkeypatch):
    from tutor_fuzzy.llm.provedores import ErroProvedor

    class _Erro400(Exception):
        code = 400

        def __str__(self):
            return "400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key."

    cli = _ClienteFalso({"gemini-3.8-flash"}, erro=_Erro400())
    with pytest.raises(ErroProvedor, match="chave do Gemini foi recusada"):
        _gemini(monkeypatch, cli, []).texto("s", [{"role": "user", "content": "oi"}])
    assert cli.pedidos == ["gemini-3.8-flash"]


def test_gemini_modelos_disponiveis_filtra_os_de_texto(monkeypatch):
    p = _gemini(monkeypatch, _ClienteFalso({"gemini-3.8-flash", "gemini-3.5-flash-lite"}))
    assert p.modelos_disponiveis() == ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


# --------------------------------------------------------------------------- verificador e app
def test_verificador_ignora_secoes_e_fontes():
    texto = ("O Sugeno usa média ponderada (Jang, seção 4.3; cap. 2, p. 389–399).\n\n"
             "*Fonte: Slides Relação e Inferência Nebulosa; Jang, seção 4.4.*")
    assert numeros_sem_respaldo(texto, {}) == []
    assert numeros_sem_respaldo("Na seção 4.3 a saída vale 0,73.", {"y": 0.5}) == ["0,73"]
    assert numeros_sem_respaldo("Resposta do gemini-3.5-flash-lite e do claude-opus-5-5.", {}) == []


def test_offline_com_fonte_passa_no_verificador():
    txt = ProvedorOffline().texto("", [{"role": "user", "content": "O que é o modelo de Sugeno?"}])
    assert "seção" in txt
    assert numeros_sem_respaldo(txt, [v.texto for v in BASE]) == []


def test_tutor_sabe_descrever_o_app():
    assert buscar("como funciona esse site? Me diga um resumo de cada funcionalidade")[0].titulo \
        == "O app Tutor Fuzzy e suas páginas"
    assert "Simulador de controle" in prompts.sistema()


class _ErroTempo(Exception):
    """Imita o httpx.ReadTimeout."""


_ErroTempo.__name__ = "ReadTimeout"


def test_gemini_tempo_esgotado_passa_para_o_proximo_modelo_sem_repetir(monkeypatch):
    avisos = []
    cli = _ClienteFalso({"gemini-3.8-flash", "gemini-3.6-flash"},
                        falhas={"gemini-3.8-flash": [_ErroTempo("timed out")]})
    p = _gemini(monkeypatch, cli, [], avisar=avisos.append)
    assert p.texto("s", [{"role": "user", "content": "oi"}]) == "Olá do gemini-3.6-flash"
    assert cli.pedidos == ["gemini-3.8-flash", "gemini-3.6-flash"]
    assert "O gemini-3.8-flash não respondeu a tempo." in avisos
    assert "Tentando o gemini-3.6-flash..." in avisos


def test_gemini_respeita_o_limite_total_de_tempo(monkeypatch):
    from tutor_fuzzy.llm.provedores import ErroProvedor
    agora = [0.0]

    def esperar(s):
        agora[0] += s

    cli = _ClienteFalso(set(), erro=_Erro503())
    original = cli.generate_content_stream

    def lento(**kw):  # cada chamada "demora" 20 s
        agora[0] += 20
        return original(**kw)

    cli.generate_content_stream = lento
    p = _gemini(monkeypatch, cli, None, relogio=lambda: agora[0], tempo_total=45)
    p.espera = esperar
    with pytest.raises(ErroProvedor, match="não respondeu a tempo"):
        p.texto("s", [{"role": "user", "content": "oi"}])
    assert len(cli.pedidos) == 3  # 20 + 1 + 20 + 2 > 45: a 4ª tentativa nem começa


def test_gemini_cliente_tem_timeout():
    from tutor_fuzzy.llm.provedores import ProvedorGemini
    c = ProvedorGemini(chave="falsa", tempo_chamada=12)._cliente()
    assert c._api_client._http_options.timeout == 12000


def test_gemini_lista_so_modelos_de_texto(monkeypatch):
    cli = _ClienteFalso(set())
    cli.list = lambda: [_Modelo("models/gemini-3.8-flash"), _Modelo("models/gemini-3.8-flash-tts"),
                        _Modelo("models/gemini-3.1-flash-image"), _Modelo("models/gemini-3.8-live")]
    assert _gemini(monkeypatch, cli).modelos_disponiveis() == ["gemini-3.8-flash"]


def test_opcoes_de_modelo(monkeypatch):
    from tutor_fuzzy.llm.provedores import MODELOS_GEMINI, OPCOES_MODELOS, MODELOS_PADRAO
    from tutor_fuzzy.ui import ia
    monkeypatch.setattr(ia, "_modelos_gemini_da_chave", lambda chave: ["gemini-3.6-flash", "gemini-9-pro"])
    op = ia.opcoes_de_modelo("gemini", "chave")
    assert op[:3] == list(MODELOS_GEMINI) and op[3] == "gemini-9-pro" and op[-1] == ia.OUTRO
    assert ia.opcoes_de_modelo("gemini", None)[:-1] == list(MODELOS_GEMINI)
    for prov, lista in OPCOES_MODELOS.items():
        assert lista[0] == MODELOS_PADRAO[prov]


class _ClienteQueCorta(_ClienteFalso):
    """Responde um trecho e avisa finish_reason = MAX_TOKENS, como o Gemini faz quando o
    limite de saída (que inclui o raciocínio interno) acaba no meio do texto."""

    def __init__(self):
        super().__init__({"gemini-3.8-flash"})
        self.configs = []

    def generate_content_stream(self, model, contents, config):
        from types import SimpleNamespace
        self.configs.append(config)
        yield _Parte("Operador OU usa o **máximo")
        fim = _Parte("")
        fim.candidates = [SimpleNamespace(finish_reason=SimpleNamespace(name="MAX_TOKENS"))]
        yield fim


def test_gemini_tem_folga_de_saida_e_avisa_quando_corta(monkeypatch):
    from tutor_fuzzy.llm.provedores import LIMITE_SAIDA_GEMINI
    cli = _ClienteQueCorta()
    p = _gemini(monkeypatch, cli)
    texto = p.texto("s", [{"role": "user", "content": "explique"}])
    # o limite pedido pelas páginas (2.000) era consumido pelo raciocínio do modelo
    assert cli.configs[0].max_output_tokens >= LIMITE_SAIDA_GEMINI >= 8192
    assert texto.startswith("Operador OU usa o **máximo")
    assert "limite de tamanho" in texto


def test_gemini_resposta_completa_nao_ganha_aviso(monkeypatch):
    p = _gemini(monkeypatch, _ClienteFalso({"gemini-3.8-flash"}))
    assert "limite de tamanho" not in p.texto("s", [{"role": "user", "content": "oi"}])
