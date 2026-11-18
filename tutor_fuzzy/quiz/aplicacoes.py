"""Aplicações reais de sistemas nebulosos, cada uma ligada a um módulo do app.

As referências foram conferidas em 18/11/2026 no Crossref (DOIs), na Scholarpedia
(verbete "Fuzzy control", que traz as páginas dos capítulos de livro), na patente
US 4.910.684 da FLSmidth e no artigo de Yasunobu, Miyamoto e Ihara na T. SICE.
"""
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
    link: str            # DOI ou página onde a referência pode ser conferida


APLICACOES: list[Aplicacao] = [
    Aplicacao(
        "O primeiro controlador nebuloso: uma máquina a vapor", "1974–1975, Queen Mary College (Londres)",
        "Ebrahim Mamdani e Sedrak Assilian controlaram uma pequena máquina a vapor de laboratório, "
        "um modelo de planta industrial, com regras linguísticas tiradas da experiência de um "
        "operador humano. O objetivo inicial era estudar um controlador com aprendizado, mas o "
        "controlador escrito só com as regras funcionou melhor do que os autores esperavam. Foi a "
        "primeira aplicação bem-sucedida da lógica nebulosa ao controle de um processo.",
        "Regras SE-ENTÃO, implicação pelo mínimo, agregação pelo máximo e defuzzificação: o "
        "método que hoje leva o nome de Mamdani.",
        "Na Inferência passo a passo, escolha o Controlador do EC3 e veja como o erro é "
        "transformado em ação pelas mesmas etapas.",
        "paginas/inferencia.py", "Inferência passo a passo",
        "E. H. Mamdani e S. Assilian, \"An experiment in linguistic synthesis with a fuzzy logic "
        "controller\", International Journal of Man-Machine Studies, 7(1), 1–13, 1975.",
        "https://doi.org/10.1016/S0020-7373(75)80002-2"),
    Aplicacao(
        "Forno de cimento", "Desde meados dos anos 1970; comercial desde 1980, FLSmidth (Dinamarca)",
        "O forno rotativo de cimento é difícil de modelar e dependia de operadores experientes. A "
        "partir de meados dos anos 1970, a dinamarquesa FLSmidth passou a controlar fornos com "
        "regras desses operadores, e vende o sistema FLS-SDR/Fuzzy desde 1980. É uma das primeiras "
        "aplicações industriais da lógica nebulosa.",
        "Controle baseado em conhecimento especialista, sem modelo matemático do processo.",
        "No Simulador de controle, abra o vazamento no tanque: o controlador nebuloso reage sem "
        "conhecer o modelo da planta, só pelas regras.",
        "paginas/controle.py", "Simulador de controle",
        "L. P. Holmblad e J.-J. Østergaard, \"Control of a cement kiln by fuzzy logic\", em M. M. "
        "Gupta e E. Sanchez (orgs.), Fuzzy Information and Decision Processes, North-Holland, 1982, "
        "p. 389–399. A data de 1980 está na patente US 4.910.684 da FLSmidth.",
        "https://patents.google.com/patent/US4910684A/en"),
    Aplicacao(
        "Metrô de Sendai", "Linha Namboku, inaugurada em 1987, Japão (Hitachi)",
        "A operação automática dos trens usa controle nebuloso preditivo para acelerar, frear e "
        "parar. Nas simulações da Hitachi que precederam a linha, o controlador parou o trem com "
        "erro de ±10 cm e mudou a posição de tração e freio com metade da frequência, o que deixa a "
        "viagem mais confortável.",
        "Controle nebuloso que avalia as consequências de cada ação possível (conforto, precisão "
        "da parada) antes de escolher.",
        "No Simulador, ligue a comparação com o liga-desliga e veja a coluna \"Variação total de "
        "u\": é o tranco no atuador que um controle suave evita.",
        "paginas/controle.py", "Simulador de controle",
        "S. Yasunobu e S. Miyamoto, \"Automatic train operation system by predictive fuzzy "
        "control\", em M. Sugeno (org.), Industrial Applications of Fuzzy Control, North-Holland, "
        "1985, p. 1–18. Resultados de simulação: S. Yasunobu, S. Miyamoto e H. Ihara, \"A fuzzy "
        "control for train automatic stop control\", Transactions of the SICE, 19(11), 873–880, 1983.",
        "https://www.jstage.jst.go.jp/article/sicetr1965/19/11/19_11_873/_article/-char/en"),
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
        "and control\", IEEE Transactions on Systems, Man, and Cybernetics, SMC-15(1), 116–132, 1985.",
        "https://doi.org/10.1109/TSMC.1985.6313399"),
    Aplicacao(
        "ANFIS: sistemas nebulosos que aprendem", "1993",
        "Jyh-Shing Roger Jang mostrou como ajustar os parâmetros de um sistema Sugeno com o "
        "treinamento de redes neurais (retropropagação combinada com mínimos quadrados). É a "
        "técnica usada no EC3 da disciplina para aproximar funções e identificar o processo.",
        "Sistema Sugeno de primeira ordem como rede adaptativa; aprendizado híbrido.",
        "No Tutor, pergunte \"o que é ANFIS?\" para ver o resumo da base de conhecimento.",
        "paginas/tutor.py", "Tutor (chat)",
        "J.-S. R. Jang, \"ANFIS: adaptive-network-based fuzzy inference system\", IEEE Transactions "
        "on Systems, Man, and Cybernetics, 23(3), 665–685, 1993.",
        "https://doi.org/10.1109/21.256541"),
    Aplicacao(
        "Produtos de consumo", "A partir de 1987, Japão",
        "O primeiro produto de consumo com lógica nebulosa chegou ao mercado em 1987. Nos anos "
        "seguintes, lavadoras, micro-ondas, câmeras e automóveis japoneses passaram a usar "
        "controladores nebulosos, e \"fuzzy\" virou argumento de venda. Em todos esses casos, "
        "poucas regras simples sobre medidas de sensores baratos substituem um modelo detalhado "
        "do processo.",
        "Variáveis linguísticas medidas por sensores e bases de regras pequenas.",
        "No Gerador de exemplos, peça um sistema para um eletrodoméstico e veja o programa validar "
        "e executar as regras propostas pela IA.",
        "paginas/gerador.py", "Gerador de exemplos",
        "K. Hirota (org.), Industrial Applications of Fuzzy Technology, Springer, 1993; D. McNeill "
        "e P. Freiberger, Fuzzy Logic, Simon & Schuster, 1993. O marco de 1987 é citado no "
        "verbete \"Fuzzy control\" da Scholarpedia.",
        "http://www.scholarpedia.org/article/Fuzzy_control"),
]
