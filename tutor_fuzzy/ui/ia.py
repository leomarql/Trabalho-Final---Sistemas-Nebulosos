"""Configuração do modelo de linguagem (barra lateral) e explicação verificada."""
from __future__ import annotations


import streamlit as st

from ..explicacao.verificacao import numeros_sem_respaldo
from ..llm import prompts
from ..llm.provedores import (MODELOS_PADRAO, OPCOES_MODELOS, PROVEDORES, ErroProvedor, ProvedorGemini,
                              ProvedorOffline, chave_do_ambiente, criar)
from . import registro


def _segredo(nome_var: str | None) -> str | None:
    if not nome_var:
        return None
    try:
        return st.secrets.get(nome_var)  # Streamlit Cloud: .streamlit/secrets.toml
    except Exception:
        return None


def config_ia():
    """Desenha a configuração na barra lateral e devolve (provedor, nível)."""
    with st.sidebar:
        st.markdown("### Inteligência artificial")
        nomes = list(PROVEDORES)
        padrao = st.session_state.get("ia_provedor")
        if padrao is None:
            padrao = next((n for n in nomes[1:] if chave_do_ambiente(n) or _segredo(PROVEDORES[n][2])),
                          "offline")
        escolha = st.selectbox("Provedor", nomes, index=nomes.index(padrao),
                               format_func=lambda n: PROVEDORES[n][0], key="ia_provedor")
        chave, modelo = None, None
        if escolha != "offline":
            var = PROVEDORES[escolha][2]
            chave_amb = chave_do_ambiente(escolha) or _segredo(var)
            chave = st.text_input("Chave de API", type="password", key=f"ia_chave_{escolha}",
                                  placeholder="usando a chave do ambiente" if chave_amb else var,
                                  help="Fica só nesta sessão do navegador; não é gravada.") or chave_amb
            modelo = _escolher_modelo(escolha, chave)
            if not chave:
                st.warning("Sem chave: as respostas vão usar o modo offline.")
                escolha = "offline"
        nivel = st.radio("Nível das explicações", ["iniciante", "avançado"], key="ia_nivel",
                         horizontal=True)
        st.caption("O programa faz todas as contas. A IA só explica, e os números que ela cita "
                   "são conferidos.")
    return criar(escolha, chave, modelo), nivel


CHAVE_IA_DA_EXECUCAO = "_ia_desta_execucao"


def ia_da_pagina():
    """(provedor, nível) para uma página. Dentro do app, a barra lateral já foi desenhada pelo
    app.py nesta execução; rodando a página sozinha (testes), desenha aqui."""
    return st.session_state.get(CHAVE_IA_DA_EXECUCAO) or config_ia()


OUTRO = "Outro (digitar o nome)"


@st.cache_data(ttl=600, show_spinner=False)
def _modelos_gemini_da_chave(chave: str) -> list[str]:
    return ProvedorGemini(chave=chave, tempo_chamada=8).modelos_disponiveis()


def opcoes_de_modelo(provedor: str, chave: str | None = None) -> list[str]:
    """Modelos sugeridos para o provedor, o padrão primeiro; no Gemini, mais os da chave."""
    opcoes = list(OPCOES_MODELOS.get(provedor, [MODELOS_PADRAO.get(provedor, "")]))
    if provedor == "gemini" and chave:
        opcoes += [m for m in _modelos_gemini_da_chave(chave) if m not in opcoes]
    return opcoes + [OUTRO]


def _rotulo(provedor: str, nome: str) -> str:
    if nome == OUTRO:
        return nome
    if nome == MODELOS_PADRAO.get(provedor):
        return f"{nome} (padrão)"
    if provedor == "gemini" and nome in OPCOES_MODELOS["gemini"]:
        return f"{nome} (gratuito)"
    return nome


def _escolher_modelo(provedor: str, chave: str | None) -> str:
    opcoes = opcoes_de_modelo(provedor, chave)
    sel = st.selectbox("Modelo", opcoes, key=f"ia_modelo_sel_{provedor}",
                       format_func=lambda n: _rotulo(provedor, n),
                       help="O padrão já vem escolhido. No Gemini, a lista inclui os modelos de "
                            "texto liberados para a sua chave.")
    if sel == OUTRO:
        return st.text_input("Nome do modelo", key=f"ia_modelo_outro_{provedor}").strip() \
            or MODELOS_PADRAO[provedor]
    return sel


def avisos_na_tela(provedor, lugar=None):
    """Mostra na tela o que o provedor está tentando (troca de modelo, nova tentativa)."""
    lugar = lugar or st.empty()
    if hasattr(provedor, "avisar"):
        modelo = getattr(provedor, "modelo", "")
        lugar.caption(f"Consultando o {modelo}...")
        provedor.avisar = lambda t: lugar.caption(t) if t else lugar.empty()
    return lugar


def mostrar_verificacao(texto: str, *referencias):
    faltando = numeros_sem_respaldo(texto, *referencias)
    if faltando:
        st.warning("Números citados que o programa não calculou: " + ", ".join(faltando)
                   + ". Confira antes de confiar neles.", icon="⚠️")
    else:
        st.caption("✅ Todos os números citados foram conferidos com o cálculo.")
    return faltando


def explicar_rastro(provedor, rastro: dict, nivel: str, *referencias, pedido: str | None = None,
                    origem: str = "Inferência passo a passo", descricao: str = ""):
    """Pede ao LLM a explicação de um cálculo, mostra o texto com a verificação e o guarda no
    registro de validação."""
    avisos_na_tela(provedor)
    try:
        texto = st.write_stream(provedor.responder(prompts.sistema(nivel), [{
            "role": "user", "content": pedido or prompts.pedido_explicacao(rastro)}]))
    except ErroProvedor as e:
        st.error(f"Não foi possível usar o modelo de linguagem: {e}")
        return None
    faltando = mostrar_verificacao(texto, rastro, *referencias)
    if not isinstance(provedor, ProvedorOffline):
        registro.anotar(origem, descricao or f"Explicar o resultado de {rastro.get('sistema', 'um cálculo')}",
                        texto, modelo_de(provedor), faltando)
    return texto


def modelo_de(provedor) -> str:
    return getattr(provedor, "modelo_usado", None) or getattr(provedor, "modelo", "") or provedor.nome
