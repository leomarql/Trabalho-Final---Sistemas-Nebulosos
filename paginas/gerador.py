import json

import streamlit as st

from tutor_fuzzy.explicacao import explicar_mamdani, explicar_sugeno
from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.llm.gerador import gerar, gerar_offline
from tutor_fuzzy.llm.provedores import ErroProvedor, ProvedorOffline
from tutor_fuzzy.ui import graficos as gr
from tutor_fuzzy.ui.ia import avisos_na_tela, ia_da_pagina

st.title("Gerador de exemplos")
provedor, nivel = ia_da_pagina()
st.markdown(
    "Descreva um problema e a IA propõe um sistema nebuloso para ele. **O programa confere tudo "
    "antes de executar**: tipos de função, ordem dos parâmetros, universos e regras. Se algo estiver "
    "errado, os erros voltam para a IA corrigir.")
if isinstance(provedor, ProvedorOffline):
    st.info("Modo offline: o gerador escolhe, entre modelos prontos e já validados (irrigação, "
            "frenagem e crédito), o mais próximo do tema. Ligue um provedor na barra lateral para "
            "gerar sistemas novos.")

c1, c2, c3 = st.columns([3, 1, 1])
tema = c1.text_input("Tema", "controle de irrigação de uma estufa")
tipo = c2.radio("Modelo", ["mamdani", "sugeno"], format_func=str.capitalize, horizontal=True)
c3.write("")
if c3.button("Gerar", type="primary", width="stretch"):
    avisos_na_tela(provedor)
    with st.spinner("Gerando e validando..."):
        try:
            st.session_state["geracao"] = gerar(provedor, tema, tipo)
        except ErroProvedor as e:
            st.warning(f"Não foi possível usar o modelo de linguagem: {e}. Enquanto isso, mostro o "
                       "modelo pronto do modo offline mais próximo do tema.", icon="⚠️")
            st.session_state["geracao"] = gerar_offline(tema, tipo)

res = st.session_state.get("geracao")
if res is None:
    st.stop()

if res.tentativas:
    with st.expander(f"Validação: {len(res.tentativas)} tentativa(s)", expanded=not res.ok):
        for i, t in enumerate(res.tentativas, 1):
            if t["problemas"]:
                st.markdown(f"**Tentativa {i}: rejeitada pelo programa**\n\n"
                            + "\n".join(f"- {p}" for p in t["problemas"]))
            else:
                st.markdown(f"**Tentativa {i}: aprovada.**")
if not res.ok:
    st.error("A IA não conseguiu propor um sistema válido. Tente reformular o tema.")
    st.stop()

s, dados = res.sistema, res.dados
st.subheader(s.nome)
if s.descricao:
    st.caption(s.descricao)

cols = st.columns(len(s.entradas) + (1 if s.tipo == "Mamdani" else 0))
valores = {}
for col, v in zip(cols, s.entradas):
    with col:
        passo = (v.maximo - v.minimo) / 100
        valores[v.nome] = st.slider(f"{v.nome} ({v.unidade})" if v.unidade else v.nome,
                                    float(v.minimo), float(v.maximo),
                                    float(dados["valores_exemplo"][v.nome]), float(passo),
                                    key=f"ger_{s.nome}_{v.nome}")
        st.plotly_chart(gr.variavel(v, valores[v.nome]), width="stretch")
r = s.inferir(valores)
if s.tipo == "Mamdani":
    with cols[-1]:
        st.markdown("&nbsp;")
        st.markdown("&nbsp;")
        st.plotly_chart(gr.agregado(r, s.saida), width="stretch")
d = r.para_dict()

st.markdown("**Regras**\n\n" + "\n".join(f"{i}. {s._texto_regra(rg)}" for i, rg in enumerate(s.regras, 1)))
textos = explicar_mamdani(d, nivel) if s.tipo == "Mamdani" else explicar_sugeno(d, nivel)
saida = d["defuzzificacao"]["saida"] if s.tipo == "Mamdani" else d["saida"]
nome_saida = s.saida.nome if s.tipo == "Mamdani" else s.nome_saida
if saida is not None:
    st.metric(nome_saida, num(saida, 3))
with st.expander("Explicação passo a passo"):
    st.markdown("\n\n".join(textos.values()))

b1, b2 = st.columns(2)
if b1.button("Abrir na inferência passo a passo"):
    st.session_state["sistema_gerado"] = dados
    st.switch_page("paginas/inferencia.py")
b2.download_button("Baixar o sistema (JSON)", json.dumps(dados, ensure_ascii=False, indent=2),
                   file_name="sistema_nebuloso.json", mime="application/json")
