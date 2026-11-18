"""Validação da IA: checkpoints automáticos e conferência humana das respostas da IA."""
import pandas as pd
import streamlit as st

from tutor_fuzzy.checkpoints import rodar
from tutor_fuzzy.ui import registro

st.title("Validação da IA")
st.markdown(
    "O enunciado pede **checkpoints críticos** de precisão e a **comparação das explicações da "
    "IA com fontes acadêmicas**. Esta página faz as duas coisas: roda os casos resolvidos à mão "
    "e lista tudo o que a IA escreveu nesta sessão, para você conferir com o livro de Jang e os "
    "slides e anotar o resultado.")

# --------------------------------------------------------------------------- checkpoints
st.subheader("1. Checkpoints do cálculo")
st.caption("Casos com resposta conhecida, recalculados agora pelo mesmo código que o app usa. "
           "Os testes automáticos do repositório (`pytest`) cobrem estes e mais de 200 outros, "
           "inclusive a comparação com o scikit-fuzzy.")
res = rodar()
st.dataframe(pd.DataFrame([{"": "✅" if r.ok else "❌", "Checkpoint": r.checkpoint.nome,
                            "Fonte": r.checkpoint.fonte, "Esperado": r.checkpoint.esperado,
                            "Calculado agora": r.obtido} for r in res]),
             hide_index=True, width="stretch")
ok = sum(r.ok for r in res)
(st.success if ok == len(res) else st.error)(f"{ok} de {len(res)} checkpoints conferem.")

# --------------------------------------------------------------------------- respostas da IA
st.subheader("2. Respostas da IA nesta sessão")
st.caption("Cada texto gerado por um modelo de linguagem (chat, explicações da Inferência e do "
           "Simulador, comentários do Quiz) aparece aqui. O verificador já conferiu os números; "
           "falta conferir os conceitos. Anote a fonte consultada (ex.: Jang, seção 3.2, ou "
           "slides de Inferência) e o veredito. O registro some ao fechar a aba, então baixe o "
           "CSV para o relatório.")

itens = registro.registros()
if not itens:
    st.info("Nenhuma resposta da IA ainda. Configure um modelo de linguagem na barra lateral e "
            "use o Tutor, a Inferência passo a passo, o Simulador ou o Quiz.")
else:
    cont = registro.resumo()
    cols = st.columns(len(cont))
    for c, (v, n) in zip(cols, cont.items()):
        c.metric(v, n)

    def _salvar(item, campo, chave):
        item[campo] = st.session_state[chave]

    for item in reversed(itens):
        i = item["id"]
        # o rótulo não muda com o veredito; senão o expansor fecharia a cada anotação
        with st.expander(f"#{i} · {item['origem']} · {item['hora']} · {item['pedido'][:80]}"):
            st.caption(f"Modelo: {item['modelo'] or 'não informado'}")
            st.markdown(f"**Pedido:** {item['pedido']}")
            with st.container(border=True):
                st.markdown(item["texto"])
            if item["numeros_sem_respaldo"]:
                st.warning(f"Números que o programa não calculou: {item['numeros_sem_respaldo']}", icon="⚠️")
            else:
                st.caption("✅ Todos os números citados foram conferidos com o cálculo.")
            for campo in ("veredito", "fonte", "observacao"):
                st.session_state.setdefault(f"val_{campo}_{i}", item[campo])
            a, b = st.columns([1, 2])
            a.radio("Veredito", registro.VEREDITOS, key=f"val_veredito_{i}",
                    on_change=_salvar, args=(item, "veredito", f"val_veredito_{i}"))
            b.text_input("Fonte consultada", key=f"val_fonte_{i}", placeholder="ex.: Jang, seção 4.2",
                         on_change=_salvar, args=(item, "fonte", f"val_fonte_{i}"))
            b.text_area("Observação ou correção", key=f"val_observacao_{i}", height=80,
                        on_change=_salvar, args=(item, "observacao", f"val_observacao_{i}"))

    st.download_button("Baixar o registro (CSV)", registro.csv_texto().encode("utf-8-sig"),
                       "validacao_ia.csv", "text/csv", type="primary")
