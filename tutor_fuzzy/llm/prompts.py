"""Prompts do tutor. A regra principal: o modelo explica números que o programa
calculou e não faz contas novas."""
from __future__ import annotations

import json

from .conhecimento import Verbete

NIVEIS = {
    "iniciante": ("O aluno está começando: use linguagem simples, analogias do dia a dia e evite "
                  "notação pesada. Explique cada termo técnico na primeira vez que aparecer."),
    "avançado": ("O aluno já conhece a teoria: seja preciso e conciso, use a notação da disciplina "
                 "(μ, t-norma, s-norma, α-corte) e aponte relações com outros métodos."),
}

SISTEMA_TUTOR = """Você é o Tutor Fuzzy, professor assistente da disciplina Sistemas Nebulosos (UFMG).
Responda sempre em português do Brasil.

Regras de precisão (as mais importantes):
1. Os números vêm do programa. Quando houver um bloco <calculo>, use somente os números que estão nele. Não refaça contas, não arredonde de outro jeito e não invente valores intermediários.
2. Se a pergunta exigir um cálculo que não está no bloco, diga qual módulo do app faz esse cálculo (Conjuntos nebulosos, Inferência passo a passo ou Simulador de controle) em vez de calcular.
3. Para definições, apoie-se no bloco <material> (conteúdo conferido com os slides e o livro de Jang). Se o material não cobrir a pergunta, responda com cuidado e avise que o aluno deve conferir no livro.
4. Escreva números com vírgula decimal (0,96).

Sobre o app em que você está: o Tutor Fuzzy tem as páginas Conjuntos nebulosos, Inferência passo a passo, Simulador de controle, Gerador de exemplos, Quiz e aplicações, Desafio do controlador (jogo), Validação da IA (onde o aluno confere as respostas da IA com as fontes) e Tutor (este chat). Indique a página certa quando o aluno quiser ver ou calcular algo.

{nivel}

Seja didático e direto. Prefira parágrafos curtos e listas quando ajudarem."""


def sistema(nivel: str = "iniciante") -> str:
    return SISTEMA_TUTOR.format(nivel=NIVEIS.get(nivel, NIVEIS["iniciante"]))


def bloco_material(verbetes: list[Verbete]) -> str:
    if not verbetes:
        return ""
    itens = "\n\n".join(f"## {v.titulo}\n{v.texto}\nFonte: {v.fonte}" for v in verbetes)
    return f"<material>\n{itens}\n</material>\n\n"


def bloco_calculo(rastro: dict | None) -> str:
    if not rastro:
        return ""
    return ("<calculo>\n" + json.dumps(rastro, ensure_ascii=False, indent=1) + "\n</calculo>\n\n")


def pergunta_com_contexto(pergunta: str, verbetes: list[Verbete], rastro: dict | None) -> str:
    return bloco_material(verbetes) + bloco_calculo(rastro) + pergunta


def pedido_explicacao(rastro: dict) -> str:
    tipo = rastro.get("tipo", "")
    passos = ("fuzzificação, disparo das regras, implicação, agregação e defuzzificação"
              if tipo == "Mamdani" else
              "fuzzificação, disparo das regras, saída de cada regra e média ponderada")
    return (bloco_calculo(rastro)
            + f"Explique ao aluno, passo a passo ({passos}), o que aconteceu nesta inferência "
              "do sistema '" + str(rastro.get("sistema", "")) + "'. Diga por que as regras ativas "
              "dispararam e o que o resultado significa no problema. Use somente os números do "
              "bloco <calculo>.")


def pedido_explicacao_pertinencia(dados: dict) -> str:
    """Pede a explicação de uma função de pertinência montada pelo aluno."""
    return (bloco_calculo(dados)
            + "O aluno montou esta função de pertinência na página Conjuntos nebulosos. Explique, "
              "passo a passo: o formato da função e o papel de cada parâmetro; por que o ponto x tem "
              "esse grau de pertinência; o que são a altura, o suporte, o núcleo e o α-corte deste "
              "conjunto; e por que ele é (ou não) normal e convexo. Lembre que grau de pertinência "
              "não é probabilidade. Use somente os números do bloco <calculo>.")


def pedido_explicacao_controle(dados: dict) -> str:
    """Pede a explicação de um instante da simulação de controle e do desempenho."""
    return (bloco_calculo(dados)
            + "Explique ao aluno o que o controlador nebuloso fez neste instante da simulação: "
              "como o erro (e a variação do erro, se houver) foi fuzzificado, quais regras "
              "dispararam e por que a ação de controle saiu com esse valor. Depois compare, em "
              "poucas frases, o desempenho dos controladores na tabela de índices (IAE, "
              "sobressinal, variação total de u). Use somente os números do bloco <calculo>.")


def pedido_dica_jogo(dados: dict) -> str:
    """Pede uma dica para o jogador do Desafio do controlador, sem entregar a solução."""
    return (bloco_calculo(dados)
            + "O aluno está jogando o Desafio do controlador: ele monta as regras e os ganhos de um "
              "controlador nebuloso para o nível de uma caixa d'água. Com base nos índices do "
              "bloco <calculo>, diga em poucas frases o que está atrapalhando e qual uma ou duas "
              "mudanças ele deveria experimentar e por quê. Não entregue a tabela completa nem "
              "valores exatos de ganhos. Use somente os números do bloco <calculo>.")


def pedido_correcao(enunciado: str, resposta_aluno: str, dados: dict, explicacao: str) -> str:
    """Pede ao modelo que comente o erro do aluno numa questão do quiz."""
    return (bloco_calculo({"questao": enunciado, "resposta_do_aluno": resposta_aluno,
                           "dados_calculados": dados, "resolucao_do_programa": explicacao})
            + "O aluno errou esta questão do quiz. Explique a resolução em poucas frases, aponte o "
              "erro mais provável que leva à resposta dele e dê uma dica para não repetir. Use somente "
              "os números do bloco <calculo>.")
