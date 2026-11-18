"""Verificador de números citados numa explicação.

O programa calcula; o texto (escrito por um modelo de linguagem ou pelos
modelos de texto offline) só pode citar números que estejam no resultado do
cálculo ou na definição do sistema. Este módulo encontra os números do texto
que não têm respaldo. É o checkpoint automático contra "alucinação numérica".

Um número do texto é aceito se for um arredondamento válido de algum número de
referência, considerando as casas decimais escritas: "0,96" aceita 0,9600 e
0,9649, mas não 0,97; "20" aceita 19,87 só se a tolerância permitir (não por
padrão: inteiros precisam bater em +-0,5).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# 1.234,56 | 0,96 | 0.96 | -3 | 25
_NUM = re.compile(r"(?<![\w,.])-?\d+(?:[.,]\d+)?(?![\w])")


@dataclass
class NumeroCitado:
    texto: str
    valor: float
    casas: int


def numeros_no_texto(texto: str) -> list[NumeroCitado]:
    achados = []
    for m in _NUM.finditer(texto):
        s = m.group(0)
        casas = len(re.split(r"[.,]", s)[1]) if re.search(r"[.,]", s) else 0
        achados.append(NumeroCitado(s, float(s.replace(",", ".")), casas))
    return achados


# Números que são rótulos de referência, e não resultados: "seção 4.3", "cap. 2", "p. 389–399",
# "equação 3", "Figura 2.4" e a linha "Fonte: ..." inteira.
_REFERENCIA = re.compile(
    r"(?i)\b(?:se[çc][ãa]o|se[çc]\.|cap[íi]tulo|cap\.|p[áa]gina|pp?\.|equa[çc][ãa]o|eq\.|figura|fig\.|"
    r"tabela|exerc[íi]cio|slide)\s*\d+(?:[.,]\d+)*(?:\s*[–-]\s*\d+(?:[.,]\d+)*)?")
_FONTE = re.compile(r"(?im)\bfontes?\s*:[^\n]*")


_NOME_MODELO = re.compile(r"(?i)\b(?:gemini|gemma|gpt|claude|o\d)-[\w.-]*")


def sem_referencias(texto: str) -> str:
    """Remove do texto os números de seção, capítulo, página, as linhas de fonte e os nomes de
    modelos de linguagem (gemini-3.8-flash)."""
    return _REFERENCIA.sub(" ", _FONTE.sub(" ", _NOME_MODELO.sub(" ", texto)))


def coletar_numeros(obj, saida: set | None = None) -> set[float]:
    """Todos os números (int/float) de uma estrutura aninhada de dicts e listas."""
    saida = set() if saida is None else saida
    if isinstance(obj, bool):
        return saida
    if isinstance(obj, (int, float)):
        saida.add(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            coletar_numeros(v, saida)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            coletar_numeros(v, saida)
    elif isinstance(obj, str):
        for n in numeros_no_texto(obj):
            saida.add(n.valor)
    return saida


def numeros_sem_respaldo(texto: str, *referencias, extras=(0, 1, 2, 3, 4, 5, 100)) -> list[str]:
    """Lista os números do texto que não correspondem a nenhum número das referências.

    `extras` são números sempre aceitos (contagens pequenas como "passo 1"
    e os limites 0 e 1 dos graus de pertinência).
    """
    ref = set(map(float, extras))
    for r in referencias:
        coletar_numeros(r, ref)
    # 1 - grau também é um número legítimo (complemento, negação)
    ref |= {round(1 - v, 12) for v in list(ref) if 0 <= v <= 1}
    # o sinal pode aparecer separado do número ("3·x - 40")
    ref |= {abs(v) for v in list(ref)}
    problemas = []
    for n in numeros_no_texto(sem_referencias(texto)):
        tol = 0.5 * 10 ** (-n.casas) + 1e-9
        if not any(abs(n.valor - v) <= tol for v in ref):
            problemas.append(n.texto)
    return problemas
