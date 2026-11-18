import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tutor_fuzzy.explicacao import explicar_mamdani, explicar_sugeno, numeros_sem_respaldo
from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.nucleo import defuzzificacao as dfz
from tutor_fuzzy.nucleo.exemplos import EXEMPLOS_MAMDANI, EXEMPLOS_SUGENO
from tutor_fuzzy.nucleo.operadores import S_NORMAS, T_NORMAS
from tutor_fuzzy.nucleo.serializacao import sistema_de_dict, sistema_para_dict
from tutor_fuzzy.nucleo.sistemas import AGREGACOES, IMPLICACOES
from tutor_fuzzy.llm.provedores import ProvedorOffline
from tutor_fuzzy.ui import graficos as gr
from tutor_fuzzy.ui.ia import ia_da_pagina, explicar_rastro

st.title("Inferência passo a passo")
provedor, nivel_ia = ia_da_pagina()

c1, c2 = st.columns([1, 2])
gerado = st.session_state.get("sistema_gerado")
tipo_gerado = "Mamdani" if gerado and gerado.get("tipo") == "mamdani" else "Sugeno"
modelo = c1.radio("Modelo", ["Mamdani", "Sugeno"], horizontal=True,
                  index=0 if not gerado or tipo_gerado == "Mamdani" else 1)
catalogo = dict(EXEMPLOS_MAMDANI if modelo == "Mamdani" else EXEMPLOS_SUGENO)
if gerado and tipo_gerado == modelo:
    def _gerado(**cfg):
        return sistema_de_dict({**gerado, "operadores": {**(gerado.get("operadores") or {}), **cfg}})
    catalogo = {f"Gerado: {gerado.get('nome', 'sistema')}": _gerado, **catalogo}
nome = c2.selectbox("Sistema de exemplo", list(catalogo))
nivel = nivel_ia  # escolhido na barra lateral

cfg = {}
with st.expander("Operadores do sistema", expanded=False):
    o1, o2, o3, o4, o5 = st.columns(5)
    padrao_e = "min" if modelo == "Mamdani" else "produto"
    cfg["e"] = o1.selectbox("E (t-norma)", list(T_NORMAS), index=list(T_NORMAS).index(padrao_e),
                            format_func=lambda k: T_NORMAS[k][0])
    cfg["ou"] = o2.selectbox("OU (s-norma)", list(S_NORMAS), format_func=lambda k: S_NORMAS[k][0])
    if modelo == "Mamdani":
        cfg["implicacao"] = o3.selectbox("Implicação", list(IMPLICACOES), format_func=IMPLICACOES.get)
        cfg["agregacao"] = o4.selectbox("Agregação", list(AGREGACOES), format_func=AGREGACOES.get)
        cfg["defuzzificacao"] = o5.selectbox("Defuzzificação", list(dfz.METODOS),
                                             format_func=lambda k: dfz.METODOS[k][0])

sistema = catalogo[nome](**cfg)
if sistema.descricao:
    st.caption(sistema.descricao)

with st.expander("Regras do sistema", expanded=False):
    for i, r in enumerate(sistema.regras, 1):
        st.markdown(f"**R{i}.** {sistema._texto_regra(r)}")

st.subheader("Entradas")
valores = {}
cols = st.columns(len(sistema.entradas))
for col, v in zip(cols, sistema.entradas):
    faixa = v.maximo - v.minimo
    passo = 10.0 ** np.floor(np.log10(faixa / 100))
    inicial = round((v.minimo + 0.6 * faixa) / passo) * passo
    unidade = f" ({v.unidade})" if v.unidade else ""
    valores[v.nome] = col.slider(f"{v.nome}{unidade}", float(v.minimo), float(v.maximo),
                                 float(inicial), float(passo),
                                 key=f"{nome}_{v.nome}")

res = sistema.inferir(valores)
d = res.para_dict()
st.session_state["ultimo_rastro"] = d
textos = explicar_mamdani(d, nivel) if modelo == "Mamdani" else explicar_sugeno(d, nivel)
ativas = {f"R{a.indice}" for a in res.ativacoes if a.grau_disparo > 0}


def tabela_regras():
    linhas = []
    for a in res.ativacoes:
        ant = " ; ".join(f"{'NÃO ' if g['negado'] else ''}{g['variavel']}={g['termo']}: {num(g['grau'], 3)}"
                         for g in a.graus_antecedentes)
        linha = {"Regra": f"R{a.indice}", "Antecedentes (graus)": ant,
                 "Operador": a.operador, "Grau de disparo": round(a.grau_disparo, 4)}
        if modelo == "Sugeno":
            linha["z da regra"] = round(a.extra["z"], 4)
            linha["peso normalizado"] = round(a.extra["w_normalizado"], 4)
        linhas.append(linha)
    df = pd.DataFrame(linhas)
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Antecedentes (graus)": st.column_config.TextColumn(width="large"),
                                "Grau de disparo": st.column_config.ProgressColumn(
                     min_value=0.0, max_value=1.0, format="%.3f")})


# --------------------------------------------------------------------------- passo 1
st.subheader("1. Fuzzificação")
cols = st.columns(len(sistema.entradas))
for col, v in zip(cols, sistema.entradas):
    with col:
        st.plotly_chart(gr.variavel(v, valores[v.nome]), width="stretch")
st.markdown(textos["fuzzificacao"])

# --------------------------------------------------------------------------- passo 2
st.subheader("2. Disparo das regras")
tabela_regras()
st.markdown(textos["regras"])

if modelo == "Mamdani":
    # ----------------------------------------------------------------------- passo 3
    st.subheader("3. Implicação")
    y = res.universo
    idx = [k for k, a in enumerate(res.ativacoes) if a.grau_disparo > 0]
    if idx:
        cols = st.columns(min(len(idx), 4))
        for j, k in enumerate(idx):
            r = sistema.regras[k]
            t_i = [t.nome for t in sistema.saida.termos].index(r.consequente)
            fig = go.Figure()
            gr.curva(fig, y, sistema.saida.termo(r.consequente).mf(y), r.consequente, t_i,
                     tracejado=True, largura=1)
            gr.curva(fig, y, res.implicados[k], "implicado", t_i, preencher=True)
            fig.add_hline(y=res.ativacoes[k].grau_disparo, line=dict(color=gr.CINZA, width=1, dash="dot"))
            with cols[j % len(cols)]:
                st.plotly_chart(gr.layout(fig, f"R{k + 1}: grau {num(res.ativacoes[k].grau_disparo, 3)}",
                                          sistema.saida.nome, altura=220),
                                width="stretch")
    st.markdown(textos["implicacao"])

    # ----------------------------------------------------------------------- passos 4 e 5
    st.subheader("4. Agregação e 5. Defuzzificação")
    outros = {dfz.METODOS[m][0].split(" (")[0]: v for m, v in res.todas_defuzz.items()
              if m != res.metodo}
    st.plotly_chart(gr.agregado(res, sistema.saida, outros if nivel == "avançado" else None),
                    width="stretch")
    st.latex(dfz.FORMULAS[res.metodo])
    st.markdown(textos["agregacao"] + "\n\n" + textos["defuzzificacao"])
    if res.todas_defuzz:
        mcols = st.columns(len(res.todas_defuzz))
        for col, (m, v) in zip(mcols, res.todas_defuzz.items()):
            col.metric(dfz.METODOS[m][0].split(" (")[0], num(v, 3),
                       help="método escolhido" if m == res.metodo else None)
else:
    st.subheader("3. Consequentes e média ponderada")
    st.markdown(textos["consequentes"])
    st.latex(r"y=\frac{\sum_i w_i\,z_i}{\sum_i w_i}")
    st.markdown(textos["saida"])
    if d["saida"] is not None:
        st.metric(d["variavel_saida"], num(d["saida"], 3))

# --------------------------------------------------------------------------- superfície
with st.expander("Superfície de controle", expanded=False):
    @st.cache_data(show_spinner="Calculando a superfície...")
    def _sup(sistema_json, n):
        s = sistema_de_dict(json.loads(sistema_json))
        if len(s.entradas) == 1:
            return s.superficie(s.entradas[0].nome, n=n)
        return s.superficie(s.entradas[0].nome, s.entradas[1].nome, n=n)

    sup = _sup(json.dumps(sistema_para_dict(sistema), sort_keys=True, ensure_ascii=False),
               101 if len(sistema.entradas) == 1 else 31)
    nome_saida = sistema.saida.nome if modelo == "Mamdani" else sistema.nome_saida
    if len(sistema.entradas) == 1:
        st.plotly_chart(gr.curva_controle(sup[0], sup[1], sistema.entradas[0].nome, nome_saida,
                                          valores[sistema.entradas[0].nome]),
                        width="stretch")
    else:
        st.plotly_chart(gr.superficie(sup[0], sup[1], sup[2], sistema.entradas[0].nome,
                                      sistema.entradas[1].nome, nome_saida),
                        width="stretch")
    st.caption("Cada ponto da superfície é uma inferência completa. Ela mostra que o sistema "
               "nebuloso é um mapeamento não linear e suave das entradas para a saída.")

# --------------------------------------------------------------------------- explicação por IA
st.subheader("Explicação da IA")
if isinstance(provedor, ProvedorOffline):
    st.caption("As explicações acima são montadas pelo próprio programa. Para uma explicação "
               "reescrita por um modelo de linguagem, escolha um provedor e informe a chave na barra "
               "lateral.")
else:
    chave_exp = json.dumps(d, sort_keys=True, ensure_ascii=False) + provedor.nome + nivel
    if st.button(f"Explicar este resultado com {provedor.nome}"):
        with st.container(border=True):
            texto = explicar_rastro(provedor, d, nivel, sistema_para_dict(sistema))
        if texto:
            st.session_state["exp_ia"] = (chave_exp, texto)
    elif st.session_state.get("exp_ia", (None,))[0] == chave_exp:
        with st.container(border=True):
            st.markdown(st.session_state["exp_ia"][1])

# --------------------------------------------------------------------------- transparência
with st.expander("O que a IA recebe (rastro do cálculo)", expanded=False):
    st.markdown("Este é o resumo do cálculo enviado ao modelo de linguagem quando o tutor está "
                "ligado. O texto que ele devolve é conferido: números que não estejam aqui são "
                "apontados como sem respaldo.")
    st.json(d, expanded=False)
    texto_total = "\n".join(textos.values())
    faltando = numeros_sem_respaldo(texto_total, d, sistema_para_dict(sistema))
    if faltando:
        st.error(f"Números sem respaldo na explicação: {', '.join(faltando)}")
    else:
        st.success("Verificação: todos os números citados na explicação acima vêm do cálculo.")
for a in res.avisos:
    st.warning(a)
