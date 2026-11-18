"""Conversa com o tutor, compartilhada pela página Tutor e pelo chat flutuante.

A resposta é gerada numa thread separada. Assim ela continua sendo escrita quando o aluno
troca de página (o Streamlit interrompe o script da página anterior, mas não a thread), e a
tela só acompanha o texto que já chegou, atualizando a cada fração de segundo.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

import streamlit as st

from ..explicacao.verificacao import numeros_sem_respaldo
from ..llm import prompts
from ..llm.conhecimento import buscar
from ..llm.provedores import ErroProvedor, ProvedorOffline
from . import registro

CHAVE_CHAT = "chat"
CHAVE_TAREFA = "chat_tarefa"
CHAVE_CFG = "chat_cfg"
CHAVE_ABERTO = "chat_flutuante_aberto"
CHAVE_NOVA = "chat_resposta_nao_lida"
INTERVALO = 0.6  # segundos entre atualizações da tela enquanto a resposta chega

SUGESTOES = ["O que é um α-corte?", "Qual a diferença entre Mamdani e Sugeno?",
             "Por que o centroide é o método mais usado em controle?",
             "Grau de pertinência é a mesma coisa que probabilidade?"]


@dataclass
class Tarefa:
    """Uma resposta sendo gerada em segundo plano."""
    pergunta: str
    texto: str = ""
    progresso: str = ""
    pronta: bool = False
    aviso: str | None = None
    notas: list[str] = field(default_factory=list)
    faltando: list[str] | None = None  # números sem respaldo (None: não verificar)
    modelo: str = ""


def historico() -> list[dict]:
    return st.session_state.setdefault(CHAVE_CHAT, [])


def tarefa_atual() -> Tarefa | None:
    return st.session_state.get(CHAVE_TAREFA)


def _gerar(t: Tarefa, provedor, nivel: str, mensagens: list[dict], verbetes, ctx, offline: bool):
    """Corpo da thread: não chama nenhuma função do Streamlit, só preenche a tarefa."""
    usou_offline = offline
    try:
        for trecho in provedor.responder(prompts.sistema(nivel), mensagens):
            t.progresso = ""
            t.texto += trecho
    except ErroProvedor as e:
        t.aviso = (f"Não foi possível usar o modelo de linguagem: {e}. Por enquanto, a resposta "
                   "vem do modo offline.")
        t.texto, usou_offline = "", True
        t.texto = "".join(ProvedorOffline().responder("", mensagens[-1:]))
    except Exception as e:  # qualquer falha inesperada não pode deixar a conversa travada
        t.aviso = f"Erro inesperado ao gerar a resposta ({type(e).__name__}). A resposta vem do modo offline."
        t.texto, usou_offline = "", True
        t.texto = "".join(ProvedorOffline().responder("", mensagens[-1:]))
    finally:
        usado = getattr(provedor, "modelo_usado", None)
        t.modelo = usado or getattr(provedor, "modelo", "") or provedor.nome
        if usado and usado != getattr(provedor, "modelo", usado):
            t.notas.append(f"O modelo {provedor.modelo} não respondeu agora (indisponível ou "
                           f"sobrecarregado); quem respondeu foi o {usado}.")
        if not offline:
            t.faltando = numeros_sem_respaldo(t.texto, ctx or {}, [v.texto for v in verbetes])
            if verbetes and not usou_offline:
                t.notas.append("Material de apoio usado: " + "; ".join(v.titulo for v in verbetes))
        t.progresso = ""
        t.pronta = True


def iniciar(pergunta: str, provedor, nivel: str, ctx: dict | None = None, pagina: str | None = None,
            em_segundo_plano: bool = True) -> Tarefa | None:
    """Registra a pergunta e começa a gerar a resposta."""
    pergunta = (pergunta or "").strip()
    if not pergunta or tarefa_atual() is not None:
        return None
    chat = historico()
    anteriores = [{"role": m["role"], "content": m["content"]} for m in chat[-10:]]
    chat.append({"role": "user", "content": pergunta})
    verbetes = buscar(pergunta)
    offline = isinstance(provedor, ProvedorOffline)
    if offline:
        ctx = None
    onde = f"(O aluno está na página {pagina} do app.)\n\n" if pagina else ""
    mensagens = anteriores + [{"role": "user", "content": onde + prompts.pergunta_com_contexto(
        pergunta, verbetes, ctx)}]
    t = Tarefa(pergunta, progresso=f"Consultando o {getattr(provedor, 'modelo', provedor.nome)}...")
    if hasattr(provedor, "avisar"):
        provedor.avisar = lambda texto: setattr(t, "progresso", texto)
    st.session_state[CHAVE_TAREFA] = t
    args = (t, provedor, nivel, mensagens, verbetes, ctx, offline)
    if em_segundo_plano and not offline:  # o modo offline responde na hora
        threading.Thread(target=_gerar, args=args, daemon=True, name="tutor-resposta").start()
    else:
        _gerar(*args)
    return t


def concluir_se_pronta() -> bool:
    """Passa a resposta pronta para o histórico. Devolve True se havia uma."""
    t = tarefa_atual()
    if t is None or not t.pronta:
        return False
    historico().append({"role": "assistant", "content": t.texto, "aviso": t.aviso,
                        "notas": list(t.notas), "faltando": t.faltando})
    if t.faltando is not None and not t.aviso:  # resposta de um modelo de linguagem
        registro.anotar("Tutor (chat)", t.pergunta, t.texto, t.modelo, t.faltando)
    del st.session_state[CHAVE_TAREFA]
    return True


def limpar():
    if tarefa_atual() is None:
        st.session_state[CHAVE_CHAT] = []


# --------------------------------------------------------------------------- tela
def _mensagem(m: dict):
    with st.chat_message(m["role"]):
        if m.get("aviso"):
            st.warning(m["aviso"], icon="⚠️")
        st.markdown(m["content"])
        for n in m.get("notas", []):
            st.caption(n)
        faltando = m.get("faltando")
        if faltando:
            st.warning("Números citados que o programa não calculou: " + ", ".join(faltando)
                       + ". Confira antes de confiar neles.", icon="⚠️")
        elif faltando is not None:
            st.caption("✅ Todos os números citados foram conferidos com o cálculo.")


def _ao_enviar(chave_entrada: str):
    cfg = st.session_state.get(CHAVE_CFG)
    if cfg:
        provedor, nivel, ctx, pagina = cfg
        iniciar(st.session_state.get(chave_entrada), provedor, nivel, ctx, pagina)


def _ao_sugerir(texto: str):
    cfg = st.session_state.get(CHAVE_CFG)
    if cfg:
        provedor, nivel, ctx, pagina = cfg
        iniciar(texto, provedor, nivel, ctx, pagina)


def painel(provedor, nivel: str, *, ctx: dict | None = None, pagina: str | None = None,
           compacto: bool = False, prefixo: str = "chat"):
    """Histórico, resposta em andamento e campo de pergunta."""
    # o envio acontece num callback, que roda antes do script; ele usa a configuração desta tela
    st.session_state[CHAVE_CFG] = (provedor, nivel, ctx, pagina)
    concluir_se_pronta()
    rodando = tarefa_atual() is not None

    if not historico() and not rodando:
        st.markdown("Pergunte qualquer coisa sobre conjuntos nebulosos, inferência ou controle."
                    + ("" if compacto else " Algumas ideias:"))
        if not compacto:
            cols = st.columns(len(SUGESTOES))
            for i, (c, s) in enumerate(zip(cols, SUGESTOES)):
                c.button(s, width="stretch", key=f"{prefixo}_sug_{i}", on_click=_ao_sugerir, args=(s,))

    def conversa():
        if concluir_se_pronta():
            st.rerun()  # termina a atualização automática e mostra a resposta completa
        caixa = st.container(height=360, border=False, autoscroll=True) if compacto else st.container()
        with caixa:
            for m in historico():
                _mensagem(m)
            t = tarefa_atual()
            if t is not None:
                with st.chat_message("assistant"):
                    if t.texto:
                        st.markdown(t.texto + " ▌")
                    else:
                        st.caption(t.progresso or "Pensando...")

    st.fragment(conversa, run_every=INTERVALO if rodando else None)()

    st.chat_input("Escreva sua pergunta" if not rodando else "Aguarde a resposta terminar...",
                  key=f"{prefixo}_entrada", disabled=rodando, on_submit=_ao_enviar,
                  args=(f"{prefixo}_entrada",))
    if historico() and not compacto:
        st.button("Limpar conversa", key=f"{prefixo}_limpar", on_click=limpar, disabled=rodando)


# --------------------------------------------------------------------------- chat flutuante
def _css_flutuante() -> str:
    escuro = getattr(st.context.theme, "type", None) == "dark"
    fundo, borda = ("#0e1117", "rgba(250,250,250,.2)") if escuro else ("#ffffff", "rgba(49,51,63,.2)")
    return f"""<style>
    .st-key-chat_janela {{position: fixed; right: 1.25rem; bottom: 1rem; z-index: 999990;
        width: min(430px, calc(100vw - 2rem)) !important; max-height: calc(100vh - 5rem);
        overflow-y: auto; background: {fundo}; border: 1px solid {borda}; border-radius: .75rem;
        padding: .6rem .9rem .9rem; box-shadow: 0 8px 28px rgba(0,0,0,.22);}}
    .st-key-chat_botao {{position: fixed; right: 1.5rem; bottom: 1.25rem; z-index: 999990;
        width: auto !important;}}
    .st-key-chat_botao button {{box-shadow: 0 4px 14px rgba(0,0,0,.18); border-radius: 999px;}}
    </style>"""


def _abrir_flutuante(aberto: bool):
    st.session_state[CHAVE_ABERTO] = aberto
    if aberto:
        st.session_state.pop(CHAVE_NOVA, None)


def _botao_minimizado():
    """Botão redondo do chat minimizado. Enquanto há resposta sendo gerada, ele se atualiza
    sozinho para avisar quando ela chega, sem recarregar a página que o aluno está usando."""
    if concluir_se_pronta():
        st.session_state[CHAVE_NOVA] = True
    if tarefa_atual() is not None:
        rotulo = "💬 Tutor (respondendo...)"
    elif st.session_state.get(CHAVE_NOVA):
        rotulo = "💬 Tutor: resposta pronta"
    else:
        rotulo = "💬 Tutor"
    with st.container(key="chat_botao"):
        # dentro de um fragmento, o clique só reexecutaria o fragmento; o painel precisa da página toda
        if st.button(rotulo, type="primary", key="chat_abrir",
                     help="Abre o chat com o tutor. Ele fica aberto até você minimizar."):
            _abrir_flutuante(True)
            st.rerun()


def flutuante(provedor, nivel: str, pagina: str):
    """Chat no canto da tela, em qualquer página. Fica aberto até o aluno minimizar: diferente
    de um popover, clicar na página não o fecha."""
    st.html(_css_flutuante())
    if not st.session_state.get(CHAVE_ABERTO, False):
        rodando = tarefa_atual() is not None
        st.fragment(_botao_minimizado, run_every=INTERVALO if rodando else None)()
        return
    with st.container(key="chat_janela"):
        topo, botao = st.columns([3, 2], vertical_alignment="center")
        topo.markdown("**💬 Tutor**")
        botao.button("➖ Minimizar", key="chat_minimizar", width="stretch", on_click=_abrir_flutuante,
                     args=(False,), help="Esconde o chat. A resposta continua sendo escrita.")
        st.caption(f"Respondendo com: {provedor.nome}. A conversa é a mesma da página Tutor.")
        painel(provedor, nivel, pagina=pagina, compacto=True, prefixo="flutuante")
