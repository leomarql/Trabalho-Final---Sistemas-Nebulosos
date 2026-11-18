"""Jogo: Desafio do controlador."""
import pandas as pd
import streamlit as st

from tutor_fuzzy.explicacao.formato import num
from tutor_fuzzy.jogo import desafio as dj
from tutor_fuzzy.llm import prompts
from tutor_fuzzy.llm.provedores import ProvedorOffline
from tutor_fuzzy.ui import graficos as gr
from tutor_fuzzy.ui.ia import explicar_rastro, ia_da_pagina

st.title("🎮 Desafio do controlador")
provedor, nivel_ia = ia_da_pagina()

estado = st.session_state.setdefault("jogo", {"melhor": {}, "tentativas": {}, "tabelas": {},
                                               "ganhos": {}, "resultado": {}, "comemorado": set()})


def liberada(n: int) -> bool:
    return n == 1 or estado["melhor"].get(n - 1, 0) >= 1


def estrelas(n: int, total: int = 3) -> str:
    return "⭐" * n + "☆" * (total - n)


total = sum(estado["melhor"].values())
st.markdown("Vila Nebulosa precisa de você para controlar a caixa d'água do bairro. Em cada fase, "
            "transforme o saber do operador em **regras nebulosas**, teste na simulação e ganhe "
            "até três estrelas. As contas são as mesmas do Simulador de controle.")
st.progress(total / (3 * len(dj.FASES)), text=f"{total} de {3 * len(dj.FASES)} estrelas")

opcoes = [f.numero for f in dj.FASES if liberada(f.numero)]
n = st.radio("Fase", opcoes, index=len(opcoes) - 1, horizontal=True, key="jogo_fase",
             format_func=lambda k: f"Fase {k} {estrelas(estado['melhor'].get(k, 0))}")
fase = dj.FASES[n - 1]
bloqueadas = [f.numero for f in dj.FASES if not liberada(f.numero)]
if bloqueadas:
    st.caption(f"🔒 Fase {bloqueadas[0]} libera quando você ganhar uma estrela na fase {bloqueadas[0] - 1}.")

# --------------------------------------------------------------------------- história e metas
st.subheader(f"Fase {n}: {fase.titulo}")
st.info(fase.historia, icon="📖")
st.markdown(f"**Sua tarefa:** {fase.tarefa}")
st.markdown("\n".join(f"{i}. {'⭐' * i} {e.texto}" for i, e in enumerate(fase.estrelas, 1)))

# --------------------------------------------------------------------------- configuração
if n not in estado["tabelas"]:
    estado["tabelas"][n] = dj.tabela_inicial(fase, estado["tabelas"].get(n - 1))
if fase.ganhos_editaveis and n not in estado["ganhos"]:
    estado["ganhos"][n] = dj.ganhos_iniciais(fase, estado["ganhos"].get(n - 1))
tabela, ganhos = estado["tabelas"][n], estado["ganhos"].get(n)


def _salvar_regra(chave_widget, celula, coluna_toda=False):
    v = st.session_state[chave_widget]
    if coluna_toda:  # fase 1: o controlador ainda não enxerga a variação do erro
        for de in dj.TERMOS:
            tabela[(celula[0], de)] = v
    else:
        tabela[celula] = v


def _rotulo(s):
    return f"{s} · {dj.NOMES_SAIDA[s]}"


def seletor(alvo, celula, rotulo, coluna_toda=False, mostrar_rotulo=True):
    chave = f"jogo_{n}_{celula[0]}{celula[1]}"
    st.session_state.setdefault(chave, tabela[celula])
    alvo.selectbox(rotulo, dj.SAIDAS, key=chave, index=None, placeholder="escolha a ação",
                   format_func=_rotulo, on_change=_salvar_regra, args=(chave, celula, coluna_toda),
                   label_visibility="visible" if mostrar_rotulo else "collapsed")


st.markdown("#### Regras")
if fase.regras_editaveis == "coluna_z":
    st.caption("Erro = referência − nível. A ação é a **variação** da abertura da válvula a cada passo.")
    c = st.columns(3)
    for alvo, e in zip(c, ["P", "Z", "N"]):
        seletor(alvo, (e, "Z"), f"SE o nível está {dj.NOMES_ERRO[e]} (erro {e}) ENTÃO", coluna_toda=True)
else:
    st.caption("Linhas: onde o nível está (erro = referência − nível). Colunas: para onde o nível "
               "está indo (variação do erro). Cada célula é uma regra SE … E … ENTÃO.")
    cab = st.columns([1.3, 1, 1, 1])
    cab[0].markdown("**erro \\ Δerro**")
    for alvo, de in zip(cab[1:], dj.TERMOS):
        alvo.markdown(f"**Δerro {de}**  \n{dj.NOMES_DERRO[de]}")
    for e in ["P", "Z", "N"]:
        linha = st.columns([1.3, 1, 1, 1])
        linha[0].markdown(f"**erro {e}**  \nnível {dj.NOMES_ERRO[e]}")
        for alvo, de in zip(linha[1:], dj.TERMOS):
            seletor(alvo, (e, de), f"erro {e}, Δerro {de}", mostrar_rotulo=False)

if fase.ganhos_editaveis:
    st.markdown("#### Ganhos")
    g = st.columns(4)
    faixas = {"ke": (0.5, 8.0, 0.5, "ganho do erro"), "kd": (0.0, 40.0, 1.0, "ganho da variação do erro"),
              "ks": (0.05, 1.0, 0.05, "ganho da saída"), "largura_z": (0.2, 1.0, 0.1, "largura do termo Z")}
    for alvo, (k, (lo, hi, passo, ajuda)) in zip(g, faixas.items()):
        chave = f"jogo_{n}_{k}"
        st.session_state.setdefault(chave, float(ganhos[k]))
        alvo.slider(k, lo, hi, step=passo, key=chave, help=ajuda,
                    on_change=lambda k=k, chave=chave: ganhos.__setitem__(k, st.session_state[chave]))

# --------------------------------------------------------------------------- jogar
completa = all(tabela[(e, "Z")] for e in dj.TERMOS) and all(tabela.values())
if st.button("▶ Testar meu controlador", type="primary", disabled=not completa):
    estado["tentativas"][n] = estado["tentativas"].get(n, 0) + 1
    estado["resultado"][n] = dj.jogar(fase, dict(tabela), dict(ganhos) if ganhos else None)
    r = estado["resultado"][n]
    estado["melhor"][n] = max(estado["melhor"].get(n, 0), r.estrelas)
    if r.estrelas == 3 and n not in estado["comemorado"]:
        estado["comemorado"].add(n)
        st.session_state["jogo_balao"] = True  # depois do rerun, senão os balões somem
    st.session_state.pop("jogo_dica_ia", None)
    st.rerun()  # atualiza as estrelas no seletor de fases
if not completa:
    st.caption("Escolha uma ação para cada regra para poder testar.")

if st.session_state.pop("jogo_balao", False):
    st.balloons()

r = estado["resultado"].get(n)
if r is not None:
    st.divider()
    tent = estado["tentativas"].get(n, 0)
    st.markdown(f"### {estrelas(r.estrelas)}  \nTentativa {tent}. Melhor nesta fase: "
                f"{estrelas(estado['melhor'].get(n, 0))}")
    i = r.indices
    if i.get("instavel"):
        st.error("O nível saiu do controle (simulação instável).")
    else:
        sims = [r.sim] + ([r.sim_pi] if r.sim_pi is not None else [])
        st.plotly_chart(gr.resposta(sims, "Nível da caixa d'água", "nível (m)", "t (s)"), width="stretch")
        linhas = [{"": "Seu controlador", "IAE": round(i["IAE"], 2),
                   "Sobressinal (%)": round(i["sobressinal_max_pct"], 1),
                   "Erro em regime (m)": round(i["erro_regime_medio"], 3),
                   "Variação total da válvula": round(i["variacao_total_u"], 2)}]
        if r.indices_pi:
            p = r.indices_pi
            linhas.append({"": "PI da prefeitura", "IAE": round(p["IAE"], 2),
                           "Sobressinal (%)": round(p["sobressinal_max_pct"], 1),
                           "Erro em regime (m)": round(p["erro_regime_medio"], 3),
                           "Variação total da válvula": round(p["variacao_total_u"], 2)})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")
        st.markdown("\n".join(f"- {'✅' if ok else '❌'} {e.texto}"
                              for ok, e in zip(r.cumpridas, fase.estrelas)))
        if r.uso_regras:
            soma = sum(r.uso_regras.values()) or 1.0
            cols = dj.TERMOS if fase.usa_derro else ["Z"]
            uso = pd.DataFrame([[f"{tabela[(e, de)]} · {num(100 * r.uso_regras[(e, de)] / soma, 0)} %"
                                 for de in cols] for e in ["P", "Z", "N"]],
                               index=[f"erro {e}" for e in ["P", "Z", "N"]],
                               columns=[f"Δerro {de}" for de in cols] if fase.usa_derro else ["ação"])
            with st.expander("Quanto cada regra trabalhou"):
                st.dataframe(uso, width="stretch")
                st.caption("Porcentagem da soma dos graus de disparo ao longo da simulação.")

    if r.estrelas == 3:
        st.success("💡 " + dj.dica(fase, r, tabela, ganhos))
    else:
        st.warning("💡 " + dj.dica(fase, r, tabela, ganhos))
    if r.estrelas == 3 and fase.licao:
        st.caption(f"O que esta fase ensina: {fase.licao}")

    if not isinstance(provedor, ProvedorOffline) and not i.get("instavel"):
        if st.button(f"Pedir uma dica a {provedor.nome}"):
            dados = dj.dados_para_ia(fase, r, tabela, ganhos)
            with st.container(border=True):
                texto = explicar_rastro(provedor, dados, nivel_ia, pedido=prompts.pedido_dica_jogo(dados),
                                        origem="Jogo", descricao=f"Dica na fase {n} ({fase.titulo})")
            if texto:
                st.session_state["jogo_dica_ia"] = (n, tent, texto)
        elif st.session_state.get("jogo_dica_ia", (None, None))[:2] == (n, tent):
            with st.container(border=True):
                st.markdown(st.session_state["jogo_dica_ia"][2])

if all(estado["melhor"].get(f.numero, 0) >= 1 for f in dj.FASES):
    st.divider()
    st.success(f"🎉 Vila Nebulosa tem água! Você completou as {len(dj.FASES)} fases com {total} de "
               f"{3 * len(dj.FASES)} estrelas. Seu Aurélio aprovaria.")

with st.expander("Recomeçar o jogo"):
    if st.button("Apagar o progresso", key="jogo_reiniciar"):
        st.session_state.pop("jogo", None)
        for k in [k for k in st.session_state if str(k).startswith("jogo_")]:
            del st.session_state[k]
        st.rerun()
