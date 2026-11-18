"""Registro das respostas da IA para a validação humana.

O enunciado pede comparar as explicações da IA com fontes acadêmicas. Cada texto gerado por um
modelo de linguagem (chat, explicação de inferência, explicação do simulador, comentário do
quiz) entra neste registro, e a página Validação da IA permite anotar a fonte consultada e o
veredito. O registro fica na sessão e pode ser baixado em CSV para o relatório.
"""
from __future__ import annotations

import csv
import io
from datetime import datetime

import streamlit as st

CHAVE = "registro_ia"
VEREDITOS = ["Não conferida", "Correta", "Parcialmente correta", "Incorreta"]
COLUNAS = ["id", "hora", "origem", "modelo", "pedido", "texto", "numeros_sem_respaldo",
           "veredito", "fonte", "observacao"]


def registros() -> list[dict]:
    return st.session_state.setdefault(CHAVE, [])


def _agora() -> datetime:
    """Hora local do navegador do aluno (o servidor publicado roda em UTC)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(st.context.timezone))
    except Exception:
        return datetime.now()


def anotar(origem: str, pedido: str, texto: str, modelo: str = "",
           faltando: list[str] | None = None) -> dict | None:
    """Guarda um texto gerado pela IA. Textos vazios não entram."""
    if not (texto or "").strip():
        return None
    lista = registros()
    item = {"id": (lista[-1]["id"] + 1) if lista else 1,
            "hora": _agora().strftime("%H:%M"), "origem": origem, "modelo": modelo,
            "pedido": pedido.strip(), "texto": texto.strip(),
            "numeros_sem_respaldo": ", ".join(faltando or []),
            "veredito": VEREDITOS[0], "fonte": "", "observacao": ""}
    lista.append(item)
    return item


def resumo() -> dict[str, int]:
    cont = {v: 0 for v in VEREDITOS}
    for r in registros():
        cont[r["veredito"]] = cont.get(r["veredito"], 0) + 1
    return cont


def csv_texto() -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUNAS, delimiter=";")
    w.writeheader()
    for r in registros():
        w.writerow({c: r.get(c, "") for c in COLUNAS})
    return buf.getvalue()
