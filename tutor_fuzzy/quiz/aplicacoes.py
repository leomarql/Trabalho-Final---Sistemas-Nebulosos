"""Aplicações reais de sistemas nebulosos, cada uma ligada a um módulo do app."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Aplicacao:
    titulo: str
    quando: str
    resumo: str
    conceitos: str
    experimento: str
    pagina: str          # caminho da página do app relacionada
    rotulo_pagina: str
    referencia: str


APLICACOES: list[Aplicacao] = [
    Aplicacao(
        "O primeiro controlador nebuloso: uma máquina a vapor", "1975, Queen Mary College (Londres)",
        "Ebrahim Mamdani e Sedrak Assilian controlaram uma máquina a vapor com caldeira usando regras "
        "linguísticas escritas a partir da experiência de um operador, como \"se a pressão está um "
        "pouco acima e subindo, diminua um pouco o aquecimento\". Foi a primeira demonstração de que "
        "as ideias de Zadeh funcionavam num processo real.",
        "Regras SE-ENTÃO, implicação pelo mínimo, agregação pelo máximo e defuzzificação: o "
        "método que hoje leva o nome de Mamdani.",
        "Na Inferência passo a passo, escolha o Controlador do EC3 e veja como o erro é "
        "transformado em ação pelas mesmas etapas.",
        "paginas/inferencia.py", "Inferência passo a passo",
        "E. H. Mamdani e S. Assilian, \"An experiment in linguistic synthesis with a fuzzy logic "
        "controller\", International Journal of Man-Machine Studies, 7(1), 1–13, 1975."),
    Aplicacao(
        "Forno de cimento", "Por volta de 1980, F.L. Smidth (Dinamarca)",
        "O forno rotativo de cimento era difícil de modelar e dependia de operadores experientes. A "
        "F.L. Smidth transformou as regras desses operadores num controlador nebuloso, considerado "
        "a primeira aplicação industrial comercial da lógica nebulosa.",
        "Controle baseado em conhecimento especialista, sem modelo matemático do processo.",
        "No Simulador de controle, abra o vazamento no tanque: o controlador nebuloso reage sem "
        "conhecer o modelo da planta, só pelas regras.",
        "paginas/controle.py", "Simulador de controle",
        "L. P. Holmblad e J.-J. Østergaard, \"Control of a cement kiln by fuzzy logic\", em M. M. "
        "Gupta e E. Sanchez (orgs.), Fuzzy Information and Decision Processes, North-Holland, 1982."),
    Aplicacao(
        "Metrô de Sendai", "1987, Japão (Hitachi)",
        "O sistema de operação automática dos trens usa controle nebuloso preditivo para acelerar e "
        "frear. O resultado relatado foi uma viagem mais suave, parada mais precisa na plataforma e "
        "menor consumo de energia do que com o controle convencional.",
        "Controle nebuloso com vários critérios (conforto, precisão, energia) combinados nas regras.",
        "No Simulador, ligue a comparação com o liga-desliga e veja a coluna \"Variação total de "
        "u\": é o tranco no atuador que um controle suave evita.",
        "paginas/controle.py", "Simulador de controle",
        "S. Yasunobu e S. Miyamoto, \"Automatic train operation system by predictive fuzzy "
        "control\", em M. Sugeno (org.), Industrial Applications of Fuzzy Control, North-Holland, 1985."),
    Aplicacao(
        "Modelos de Takagi-Sugeno", "1985",
        "Tomohiro Takagi e Michio Sugeno propuseram regras cujo consequente é uma função das "
        "entradas. Com isso, um sistema nebuloso pode ser identificado a partir de dados e usado "
        "como modelo de um processo, e não só como controlador.",
        "Consequente funcional e saída por média ponderada.",
        "Na Inferência passo a passo, escolha o modelo Sugeno e compare a superfície com a do "
        "Mamdani para o mesmo problema de climatização.",
        "paginas/inferencia.py", "Inferência passo a passo",
        "T. Takagi e M. Sugeno, \"Fuzzy identification of systems and its applications to modeling "
        "and control\", IEEE Transactions on Systems, Man, and Cybernetics, 15(1), 116–132, 1985."),
    Aplicacao(
        "ANFIS: sistemas nebulosos que aprendem", "1993",
        "Jyh-Shing Roger Jang mostrou como ajustar os parâmetros de um sistema Sugeno com o "
        "treinamento de redes neurais (retropropagação combinada com mínimos quadrados). É a "
        "técnica usada no EC3 da disciplina para aproximar funções e identificar o processo.",
        "Sistema Sugeno de primeira ordem como rede adaptativa; aprendizado híbrido.",
        "No Tutor, pergunte \"o que é ANFIS?\" para ver o resumo da base de conhecimento.",
        "paginas/tutor.py", "Tutor (chat)",
        "J.-S. R. Jang, \"ANFIS: adaptive-network-based fuzzy inference system\", IEEE Transactions "
        "on Systems, Man, and Cybernetics, 23(3), 665–685, 1993."),
    Aplicacao(
        "Eletrodomésticos e câmeras", "Início dos anos 1990, Japão",
        "Lavadoras que escolhem o tempo de lavagem pela carga e pela sujeira da água, "
        "condicionadores de ar, panelas de arroz, foco automático e estabilização de imagem em "
        "câmeras: a lógica nebulosa virou argumento de venda. Em todos esses casos, poucas regras "
        "simples substituem um modelo detalhado do processo.",
        "Variáveis linguísticas medidas por sensores baratos e bases de regras pequenas.",
        "No Gerador de exemplos, peça um sistema para um eletrodoméstico e veja o programa validar "
        "e executar as regras propostas pela IA.",
        "paginas/gerador.py", "Gerador de exemplos",
        "D. McNeill e P. Freiberger, Fuzzy Logic, Simon & Schuster, 1993 (panorama histórico)."),
]
