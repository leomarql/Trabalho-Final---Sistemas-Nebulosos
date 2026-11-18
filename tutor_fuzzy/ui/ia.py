"""Configuração do modelo de linguagem (barra lateral) e explicação verificada."""
from __future__ import annotations

import os

import streamlit as st

from ..explicacao.verificacao import numeros_sem_respaldo
from ..llm import prompts
from ..llm.conhecimento import buscar
from ..llm.provedores import MODELOS_PADRAO, PROVEDORES, ErroProvedor, chave_do_ambiente, criar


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
            modelo = st.text_input("Modelo", MODELOS_PADRAO[escolha], key=f"ia_modelo_{escolha}")
            if not chave:
                st.warning("Sem chave: as respostas vão usar o modo offline.")
                escolha = "offline"
        nivel = st.radio("Nível das explicações", ["iniciante", "avançado"], key="ia_nivel",
                         horizontal=True)
        st.caption("O programa faz todas as contas. A IA só explica, e os números que ela cita "
                   "são conferidos.")
    return criar(escolha, chave, modelo), nivel


def mostrar_verificacao(texto: str, *referencias):
    faltando = numeros_sem_respaldo(texto, *referencias)
    if faltando:
        st.warning("Números citados que o programa não calculou: " + ", ".join(faltando)
                   + ". Confira antes de confiar neles.", icon="⚠️")
    else:
        st.caption("✅ Todos os números citados foram conferidos com o cálculo.")
    return faltando


def explicar_rastro(provedor, rastro: dict, nivel: str, *referencias):
    """Pede ao LLM a explicação de um cálculo e mostra o texto com a verificação."""
    try:
        texto = st.write_stream(provedor.responder(prompts.sistema(nivel),
                                                   [{"role": "user",
                                                     "content": prompts.pedido_explicacao(rastro)}]))
    except ErroProvedor as e:
        st.error(f"Não foi possível usar o modelo de linguagem: {e}")
        return None
    mostrar_verificacao(texto, rastro, *referencias)
    return texto
