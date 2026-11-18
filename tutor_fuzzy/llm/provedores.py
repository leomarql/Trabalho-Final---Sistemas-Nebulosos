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
            raise ErroProvedor(f"erro da API da Anthropic ({e.status_code}): {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise ErroProvedor("sem conexão com a API da Anthropic") from e


# ---------------------------------------------------------------------------
@dataclass
class ProvedorGemini(Provedor):
    chave: str | None = None
    modelo: str = field(default_factory=lambda: os.environ.get("TUTOR_GEMINI_MODELO", "gemini-flash-latest"))
    nome: str = "Gemini (Google)"

    def responder(self, sistema, mensagens, max_tokens=2000):
        try:
            from google import genai
            from google.genai import types
        except ImportError as e:
            raise ErroProvedor("instale o pacote 'google-genai' (pip install google-genai)") from e
        chave = self.chave or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        client = genai.Client(api_key=chave)
        conteudo = [types.Content(role="model" if m["role"] == "assistant" else "user",
                                  parts=[types.Part(text=m["content"])]) for m in mensagens]
        try:
            for parte in client.models.generate_content_stream(
                    model=self.modelo, contents=conteudo,
                    config=types.GenerateContentConfig(system_instruction=sistema,
                                                       max_output_tokens=max_tokens)):
                if parte.text:
                    yield parte.text
        except Exception as e:  # o SDK do Google não tem uma hierarquia de erros estável
            msg = str(e)
            if "API_KEY_INVALID" in msg or "API key not valid" in msg:
                raise ErroProvedor("chave do Gemini inválida; confira a chave no Google AI Studio") from e
            if "NOT_FOUND" in msg or "404" in msg:
                raise ErroProvedor(f"o modelo '{self.modelo}' não está disponível para esta chave; "
                                   "use 'gemini-flash-latest' no campo Modelo") from e
            if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                raise ErroProvedor("limite gratuito do Gemini atingido; espere um minuto e tente "
                                   "de novo") from e
            raise ErroProvedor(f"erro no Gemini: {msg[:300]}") from e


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
        except openai.OpenAIError as e:
            raise ErroProvedor(f"erro na OpenAI: {e}") from e


# ---------------------------------------------------------------------------
# O Gemini vem primeiro entre os provedores online porque a chave do Google AI Studio é
# gratuita. "gemini-flash-latest" é um apelido que o Google aponta sempre para o Flash atual.
PROVEDORES = {
    "offline": ("Offline (sem chave de API)", ProvedorOffline, None),
    "gemini": ("Gemini (Google)", ProvedorGemini, "GEMINI_API_KEY"),
    "claude": ("Claude (Anthropic)", ProvedorClaude, "ANTHROPIC_API_KEY"),
    "openai": ("OpenAI", ProvedorOpenAI, "OPENAI_API_KEY"),
}

MODELOS_PADRAO = {"gemini": "gemini-flash-latest", "claude": "claude-opus-5-5", "openai": "gpt-4.1-mini"}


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
