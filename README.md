# Tutor Fuzzy

**Sistemas nebulosos explicados com IA generativa.** Trabalho final da disciplina
Sistemas Nebulosos (UFMG), tema "Professor de IA". Formato escolhido: programa interativo,
acompanhado de um vídeo curto de demonstração.

A ideia central: **o programa calcula e a IA explica.** Toda conta (pertinência, operadores,
inferência, defuzzificação, simulação) é feita por código testado. O texto, gerado offline ou
por um modelo de linguagem, recebe só o rastro desse cálculo, e um verificador automático
aponta qualquer número citado que o programa não tenha calculado.

## Como executar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Para os testes (checkpoints de precisão):

```bash
pip install -r requirements-dev.txt
pytest
```

## Módulos

| Módulo | Situação |
|---|---|
| Conjuntos nebulosos: funções de pertinência, clássico x nebuloso, α-cortes, t-normas, s-normas, complementos, modificadores | pronto |
| Inferência passo a passo: Mamdani e Sugeno, com explicação de cada passo e superfície de controle | pronto |
| Simulador de controle (controlador do EC3 e uma planta didática) | em construção |
| Tutor (chat) com provedor de LLM trocável e modo sem chave de API | em construção |
| Gerador de exemplos: o LLM propõe um sistema em JSON, o programa valida e executa | em construção (o validador já existe em `tutor_fuzzy/nucleo/serializacao.py`) |
| Quiz e aplicações reais | em construção |
| Jogo: desafio de projetar um controlador nebuloso | em construção |

## Estrutura

```
app.py                      navegação do Streamlit
paginas/                    uma página por módulo
tutor_fuzzy/nucleo/         cálculo (sem interface e sem LLM)
  pertinencia.py            trimf, trapmf, gaussmf, gbellmf, sigmf, singleton
  operadores.py             complementos, t-normas, s-normas, modificadores, α-corte etc.
  relacoes.py               relações, composição max-min, modus ponens generalizado
  defuzzificacao.py         centroide, bissetriz, MOM, SOM, LOM
  variaveis.py              variáveis linguísticas e regras
  sistemas.py               Mamdani e Sugeno com rastro completo do cálculo
  serializacao.py           sistema <-> JSON, com validação
  exemplos.py               gorjeta, climatização, controlador do EC3, Sugeno didático
tutor_fuzzy/explicacao/     textos offline e verificador de números
tutor_fuzzy/ui/             gráficos Plotly
tests/                      checkpoints de precisão (ver docs/checkpoints.md)
```

## Precisão técnica

Os resultados são conferidos contra exemplos resolvidos à mão, o exercício de inferência dos
slides da disciplina, resultados analíticos, o código do EC3 e o scikit-fuzzy. A lista
completa está em [docs/checkpoints.md](docs/checkpoints.md).

As definições seguem os slides do prof. Walmir Caminhas e o livro-texto (Jang, Sun e Mizutani,
*Neuro-Fuzzy and Soft Computing*). A ordem dos parâmetros das funções de pertinência é a do
Fuzzy Logic Toolbox do MATLAB, usada nas aulas.

## Uso de IA no desenvolvimento

O código foi desenvolvido com o auxílio do Claude Code (Anthropic). A validação do conteúdo,
a narração do vídeo e a revisão final são do autor.
