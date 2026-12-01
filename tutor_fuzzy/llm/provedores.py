"""Provedores de modelo de linguagem trocáveis.

* Offline: não usa rede nem chave; responde com a base de conhecimento e com as
  explicações montadas a partir do cálculo. É o modo padrão, para o app sempre
  funcionar na avaliação.
* Claude (Anthropic), Gemini (Google) e OpenAI: usados quando há chave de API.
  As bibliotecas de cada um só são importadas quando o provedor é escolhido.

Todos expõem a mesma interface: `responder(sistema, mensagens)` devolve um
iterador de trechos de texto (streaming), e `texto(...)` junta tudo.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Iterator

Mensagens = list[dict]  # [{"role": "user"|"assistant", "content": str}]


class ErroProvedor(RuntimeError):
    pass


class Provedor:
    nome = ""
    precisa_chave = True

    def responder(self, sistema: str, mensagens: Mensagens, max_tokens: int = 2000) -> Iterator[str]:
        raise NotImplementedError

    def texto(self, sistema: str, mensagens: Mensagens, max_tokens: int = 2000) -> str:
        return "".join(self.responder(sistema, mensagens, max_tokens))


# ---------------------------------------------------------------------------
@dataclass
class ProvedorOffline(Provedor):
    """Responde sem LLM. A resposta para uma pergunta livre vem da base de
    conhecimento; a explicação de um cálculo vem de `tutor_fuzzy.explicacao`."""

    nome: str = "Offline (sem chave de API)"
    precisa_chave: bool = False

    def responder(self, sistema, mensagens, max_tokens=2000):
        from .conhecimento import buscar
        import re
        pergunta = next((m["content"] for m in reversed(mensagens) if m["role"] == "user"), "")
        # ignora os blocos de contexto que o app anexa à pergunta
        pergunta = re.sub(r"<(material|calculo)>.*?</\1>", "", pergunta, flags=re.S)
        # e a nota da página onde o aluno está (chat flutuante), que puxaria o verbete do app
        pergunta = re.sub(r"\(O aluno está na página .*? do app\.\)", "", pergunta, flags=re.S)
        achados = buscar(pergunta)
        if not achados:
            yield ("Não encontrei esse assunto na base de conhecimento do modo offline. Tente "
                   "palavras como *t-norma*, *α-corte*, *Mamdani*, *Sugeno*, *defuzzificação* ou "
                   "*controle nebuloso*, ou ligue um modelo de linguagem na barra lateral.")
            return
        v = achados[0]
        yield f"**{v.titulo}**\n\n{v.texto}\n\n*Fonte: {v.fonte}.*"
        if len(achados) > 1:
            yield "\n\nVeja também: " + ", ".join(f"*{a.titulo}*" for a in achados[1:]) + "."


# ---------------------------------------------------------------------------
@dataclass
class ProvedorClaude(Provedor):
    chave: str | None = None
    modelo: str = "claude-opus-5-5"
    esforco: str = "low"  # respostas de tutor não precisam de raciocínio longo
    nome: str = "Claude (Anthropic)"

    def responder(self, sistema, mensagens, max_tokens=2000):
        try:
            import anthropic
        except ImportError as e:
            raise ErroProvedor("instale o pacote 'anthropic' (pip install anthropic)") from e
        client = anthropic.Anthropic(api_key=self.chave) if self.chave else anthropic.Anthropic()
        try:
            with client.beta.messages.stream(
                model=self.modelo,
                max_tokens=max(max_tokens, 4000),
                system=sistema,
                messages=mensagens,
                output_config={"effort": self.esforco},
                # se o modelo recusar, a própria API tenta de novo com um modelo de reserva
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream:
                for trecho in stream.text_stream:
                    yield trecho
                final = stream.get_final_message()
            if final.stop_reason == "refusal":
                yield "\n\n*(O modelo recusou responder a esta pergunta.)*"
            elif final.stop_reason == "max_tokens":
                yield "\n\n*(Resposta cortada pelo limite de tamanho.)*"
        except anthropic.AuthenticationError as e:
            raise ErroProvedor("chave da Anthropic inválida") from e
        except anthropic.RateLimitError as e:
            raise ErroProvedor("limite de uso da API atingido; tente de novo em instantes") from e
        except anthropic.APIStatusError as e:
            raise ErroProvedor("os servidores da Anthropic estão sobrecarregados agora; tente de novo "
                               "em alguns minutos" if e.status_code in (500, 502, 503, 529) else
                               f"a API da Anthropic devolveu um erro (código {e.status_code})") from e
        except anthropic.APIConnectionError as e:
            raise ErroProvedor("sem conexão com a API da Anthropic") from e


# ---------------------------------------------------------------------------
# Modelos do plano gratuito do Google AI Studio, do preferido para o reserva (lista oficial
# conferida em 18/11/2026). Os modelos 2.5 só atendem quem já os usava, e o apelido
# "gemini-flash-latest" nem sempre funciona com chaves novas.
MODELOS_GEMINI = ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite")


def _codigo_erro(e: Exception) -> int | None:
    codigo = getattr(e, "code", None)
    if isinstance(codigo, int):
        return codigo
    import re
    m = re.match(r"\s*(\d{3})\b", str(e))
    return int(m.group(1)) if m else None


def _tipo_falha(e: Exception) -> str:
    """Classifica um erro do Gemini.

    "chave": chave inválida ou sem permissão (não adianta tentar outro modelo);
    "modelo": o modelo não existe para esta chave;
    "cota": limite gratuito do modelo (a cota é por modelo, então vale tentar outro);
    "tempo": o servidor não respondeu dentro do prazo (vale tentar outro modelo, não repetir);
    "instavel": servidor sobrecarregado, erro interno ou falha de rede (vale esperar e repetir);
    "outro": qualquer outra coisa.
    """
    msg, codigo = str(e), _codigo_erro(e)
    nome = type(e).__name__.lower()
    if "API_KEY_INVALID" in msg or "API key not valid" in msg or codigo in (401, 403) \
            or "PERMISSION_DENIED" in msg:
        return "chave"
    if codigo == 404 or "NOT_FOUND" in msg:
        return "modelo"
    if codigo == 429 or "RESOURCE_EXHAUSTED" in msg:
        return "cota"
    if isinstance(e, TimeoutError) or "timeout" in nome or codigo in (408, 504) \
            or "DEADLINE_EXCEEDED" in msg:
        return "tempo"
    if codigo in (500, 502, 503) or "UNAVAILABLE" in msg:
        return "instavel"
    if isinstance(e, (ConnectionError, OSError)) or any(
            t in nome for t in ("connect", "network", "remoteprotocol", "readerror")):
        return "instavel"
    return "outro"


_AVISOS_GEMINI = {
    "chave": "a chave do Gemini foi recusada. Confira se copiou a chave inteira do Google AI Studio "
             "ou crie uma nova",
    "cota": "o limite gratuito do Gemini foi atingido em todos os modelos tentados. Espere um "
            "minuto e pergunte de novo",
    "instavel": "os servidores do Gemini estão sobrecarregados ou fora do ar agora. Tentei de novo "
                "e também outros modelos gratuitos, sem sucesso. Espere alguns minutos e pergunte "
                "de novo",
    "tempo": "o Gemini não respondeu a tempo. Os servidores parecem lentos agora; espere alguns "
             "minutos e pergunte de novo",
}

# Variantes que não servem para conversa em texto, mesmo aceitando generateContent.
_NAO_TEXTO = ("tts", "image", "live", "embedding", "robotics", "transcribe", "audio",
              "computer-use", "omni", "banana")


LIMITE_SAIDA_GEMINI = 8192


def _atingiu_limite(parte) -> bool:
    """True se o Gemini avisou que parou por limite de tokens (finish_reason MAX_TOKENS)."""
    try:
        for c in getattr(parte, "candidates", None) or []:
            motivo = getattr(c, "finish_reason", None)
            if motivo is not None and "MAX_TOKENS" in str(getattr(motivo, "name", motivo)):
                return True
    except Exception:
        pass
    return False


@dataclass
class ProvedorGemini(Provedor):
    chave: str | None = None
    modelo: str = field(default_factory=lambda: os.environ.get("TUTOR_GEMINI_MODELO", MODELOS_GEMINI[0]))
    nome: str = "Gemini (Google)"
    reserva: bool = True          # tenta os outros modelos gratuitos se este falhar
    repeticoes: int = 2           # novas tentativas no mesmo modelo quando o servidor está instável
    espera_base: float = 1.0      # segundos; dobra a cada nova tentativa (1 s, 2 s)
    tempo_chamada: float = 30.0   # segundos sem receber nada do servidor antes de desistir da chamada
    tempo_total: float = 75.0     # segundos, somando todas as tentativas e modelos
    espera: object = field(default=None, repr=False)   # função de espera (os testes trocam)
    relogio: object = field(default=None, repr=False)  # função de tempo (os testes trocam)
    avisar: object = field(default=None, repr=False)   # recebe mensagens de progresso para a tela
    modelo_usado: str | None = None

    def _cliente(self):
        try:
            from google import genai
            from google.genai import types
        except ImportError as e:
            raise ErroProvedor("instale o pacote 'google-genai' (pip install google-genai)") from e
        chave = self.chave or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        # Sem timeout, o SDK espera para sempre quando o servidor aceita a conexão e não responde.
        return genai.Client(api_key=chave,
                            http_options=types.HttpOptions(timeout=int(self.tempo_chamada * 1000)))

    def modelos_disponiveis(self, client=None) -> list[str]:
        """Modelos Gemini de texto que esta chave pode usar (lista vazia se a consulta falhar)."""
        try:
            client = client or self._cliente()
            nomes = []
            for m in client.models.list():
                acoes = m.supported_actions or []
                nome = (m.name or "").removeprefix("models/")
                if nome.startswith("gemini") and "generateContent" in acoes \
                        and not any(t in nome for t in _NAO_TEXTO):
                    nomes.append(nome)
            return sorted(nomes)
        except Exception:
            return []

    def _esperar(self, segundos: float):
        import time
        (self.espera or time.sleep)(segundos)

    def _agora(self) -> float:
        import time
        return (self.relogio or time.monotonic)()

    def _aviso(self, texto: str):
        if callable(self.avisar):
            self.avisar(texto)

    def responder(self, sistema, mensagens, max_tokens=2000):
        try:
            from google.genai import types
        except ImportError as e:
            raise ErroProvedor("instale o pacote 'google-genai' (pip install google-genai)") from e
        client = self._cliente()
        conteudo = [types.Content(role="model" if m["role"] == "assistant" else "user",
                                  parts=[types.Part(text=m["content"])]) for m in mensagens]
        # Nos Gemini 3.x o limite de saída inclui os tokens de "raciocínio" interno do modelo. Com
        # 2.000, as explicações de um cálculo (prompt grande, mais raciocínio) eram cortadas no
        # meio. Por isso o piso é bem maior; o texto visível continua curto pelo prompt.
        config = types.GenerateContentConfig(system_instruction=sistema,
                                             max_output_tokens=max(max_tokens, LIMITE_SAIDA_GEMINI))
        candidatos = [self.modelo] + ([m for m in MODELOS_GEMINI if m != self.modelo] if self.reserva else [])
        falhas: list[str] = []
        self.modelo_usado = None
        inicio = self._agora()
        for n_modelo, modelo in enumerate(candidatos):
            for tentativa in range(self.repeticoes + 1):
                if self._agora() - inicio > self.tempo_total:
                    raise ErroProvedor(_AVISOS_GEMINI["tempo"])
                if n_modelo or tentativa:
                    self._aviso(f"Tentando de novo com o {modelo}..." if tentativa else
                                f"Tentando o {modelo}...")
                produziu = False
                try:
                    cortada = False
                    for parte in client.models.generate_content_stream(model=modelo, contents=conteudo,
                                                                       config=config):
                        if parte.text:
                            if not produziu:
                                self._aviso("")
                            produziu = True
                            yield parte.text
                        cortada = cortada or _atingiu_limite(parte)
                    self.modelo_usado = modelo
                    if cortada and produziu:
                        yield ("\n\n*(A resposta chegou ao limite de tamanho do modelo e foi cortada "
                               "aqui. Peça de novo ou faça uma pergunta mais específica.)*")
                    return
                except ErroProvedor:
                    raise
                except Exception as e:  # o SDK do Google não tem uma hierarquia de erros estável
                    tipo = _tipo_falha(e)
                    if produziu:  # o texto já começou a aparecer: não dá para trocar de modelo
                        yield "\n\n*(A resposta foi interrompida por uma falha no Gemini.)*"
                        return
                    if tipo == "chave":
                        raise ErroProvedor(_AVISOS_GEMINI["chave"]) from e
                    if tipo == "outro":
                        raise ErroProvedor(f"o Gemini devolveu um erro inesperado (código "
                                           f"{_codigo_erro(e) or 'desconhecido'})") from e
                    motivo = {"modelo": "não está disponível para esta chave",
                              "cota": "atingiu o limite gratuito",
                              "tempo": "não respondeu a tempo",
                              "instavel": "está sobrecarregado"}[tipo]
                    self._aviso(f"O {modelo} {motivo}.")
                    if tipo == "instavel" and tentativa < self.repeticoes:
                        self._esperar(self.espera_base * 2 ** tentativa)
                        continue
                    falhas.append(tipo)
                    break  # próximo modelo
        self._aviso("")
        if falhas and all(f == "modelo" for f in falhas):
            disponiveis = self.modelos_disponiveis(client)
            dica = (" Modelos liberados para esta chave: " + ", ".join(disponiveis[:12])
                    + ". Escolha um deles no campo Modelo da barra lateral.") if disponiveis else ""
            raise ErroProvedor("nenhum destes modelos está disponível para esta chave: "
                               + ", ".join(candidatos) + "." + dica)
        causa = next((c for c in ("instavel", "tempo", "cota") if c in falhas), "instavel")
        raise ErroProvedor(_AVISOS_GEMINI[causa])


# ---------------------------------------------------------------------------
@dataclass
class ProvedorOpenAI(Provedor):
    chave: str | None = None
    modelo: str = field(default_factory=lambda: os.environ.get("TUTOR_OPENAI_MODELO", "gpt-4.1-mini"))
    nome: str = "OpenAI"

    def responder(self, sistema, mensagens, max_tokens=2000):
        try:
            import openai
        except ImportError as e:
            raise ErroProvedor("instale o pacote 'openai' (pip install openai)") from e
        client = openai.OpenAI(api_key=self.chave) if self.chave else openai.OpenAI()
        try:
            stream = client.chat.completions.create(
                model=self.modelo, stream=True, max_tokens=max_tokens,
                messages=[{"role": "system", "content": sistema}, *mensagens])
            for ev in stream:
                if ev.choices and ev.choices[0].delta.content:
                    yield ev.choices[0].delta.content
        except openai.AuthenticationError as e:
            raise ErroProvedor("chave da OpenAI inválida") from e
        except openai.RateLimitError as e:
            raise ErroProvedor("limite de uso da OpenAI atingido; espere um pouco e tente de novo") from e
        except openai.APIConnectionError as e:
            raise ErroProvedor("sem conexão com a API da OpenAI") from e
        except openai.APIStatusError as e:
            raise ErroProvedor(f"a OpenAI devolveu um erro (código {e.status_code})") from e
        except openai.OpenAIError as e:
            raise ErroProvedor("erro inesperado na OpenAI") from e


# ---------------------------------------------------------------------------
# O Gemini vem primeiro entre os provedores online porque a chave do Google AI Studio é
# gratuita.
PROVEDORES = {
    "offline": ("Offline (sem chave de API)", ProvedorOffline, None),
    "gemini": ("Gemini (Google)", ProvedorGemini, "GEMINI_API_KEY"),
    "claude": ("Claude (Anthropic)", ProvedorClaude, "ANTHROPIC_API_KEY"),
    "openai": ("OpenAI", ProvedorOpenAI, "OPENAI_API_KEY"),
}

MODELOS_PADRAO = {"gemini": MODELOS_GEMINI[0], "claude": "claude-opus-5-5", "openai": "gpt-4.1-mini"}

# Opções do campo Modelo na barra lateral (a primeira é a padrão). O Gemini ainda acrescenta os
# modelos de texto liberados para a chave, e todos têm a opção de digitar outro nome.
OPCOES_MODELOS = {
    "gemini": list(MODELOS_GEMINI),
    "claude": ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"],
    "openai": ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini"],
}


def criar(nome: str, chave: str | None = None, modelo: str | None = None) -> Provedor:
    if nome not in PROVEDORES:
        raise ValueError(f"provedor desconhecido: {nome!r}")
    cls = PROVEDORES[nome][1]
    if nome == "offline":
        return cls()
    kwargs = {"chave": chave or None}
    if modelo:
        kwargs["modelo"] = modelo
    return cls(**kwargs)


def chave_do_ambiente(nome: str) -> str | None:
    var = PROVEDORES[nome][2]
    if var is None:
        return None
    return os.environ.get(var) or (os.environ.get("GOOGLE_API_KEY") if nome == "gemini" else None)
