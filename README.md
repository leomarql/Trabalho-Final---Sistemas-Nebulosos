# Tutor Fuzzy

**Sistemas nebulosos explicados com IA generativa.** Trabalho final da disciplina
Sistemas Nebulosos (UFMG), tema "Professor de IA". Formato escolhido: programa interativo,
acompanhado de um vídeo de demonstração narrado pelo autor.

A ideia central: **o programa calcula e a IA explica.** Toda conta (pertinência, operadores,
inferência, defuzzificação, simulação) é feita por código testado. O texto, gerado offline ou
por um modelo de linguagem, recebe só o rastro desse cálculo, e um verificador automático
aponta qualquer número citado que o programa não tenha calculado.

## App publicado

**Link:** <https://tutor-fuzzy-ufmg.streamlit.app/>

Vídeo de demonstração (7 min 30 s): <https://youtu.be/RpNpgKihbyE>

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

## Publicar no Streamlit Community Cloud

Passo a passo curto em [docs/publicar.md](docs/publicar.md): entrar em
<https://share.streamlit.io> com o GitHub, criar o app (`main`, `app.py`, Python 3.13) e colar
`GEMINI_API_KEY = "..."` em **Advanced settings → Secrets**. A chave fica só nos Secrets do
Streamlit; o código a lê por `st.secrets` e o arquivo local `.streamlit/secrets.toml` é ignorado
pelo git.

## Módulos

| Módulo | Situação |
|---|---|
| Conjuntos nebulosos: funções de pertinência, clássico x nebuloso, α-cortes, t-normas, s-normas, complementos, modificadores | pronto |
| Inferência passo a passo: Mamdani e Sugeno, com explicação de cada passo, superfície de controle e explicação por IA | pronto |
| Simulador de controle: tanque de nível e processo do EC3, nebuloso x PI x liga-desliga, regras ativas em cada instante e explicação do instante pela IA | pronto |
| Gerador de exemplos: a IA propõe um sistema em JSON, o programa valida, devolve os erros para correção e executa | pronto |
| Tutor (chat) com provedor trocável (offline, Claude, Gemini, OpenAI) e base de conhecimento conferida; também como chat flutuante em todas as páginas (fica aberto até ser minimizado), com a resposta gerada em segundo plano | pronto |
| Quiz com valores sorteados e correção explicada; aplicações reais ligadas aos módulos | pronto |
| Validação da IA: checkpoints rodados pelo app e registro das respostas da IA para conferência com o livro e os slides (CSV) | pronto |
| Jogo Desafio do controlador: 4 fases com história, regras e ganhos escolhidos pelo aluno, estrelas por IAE e sobressinal, comparação com o PI, vazamento e dicas (offline e da IA) | pronto |

### Modelo de linguagem

O app funciona sem chave de API (modo offline). O provedor online padrão é o **Gemini**, com
chave gratuita do Google AI Studio: o passo a passo está em
[docs/configurar_ia.md](docs/configurar_ia.md). Claude e OpenAI também funcionam
(`pip install -r requirements-llm.txt` e as variáveis `ANTHROPIC_API_KEY` ou `OPENAI_API_KEY`).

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
tutor_fuzzy/quiz/           questões sorteadas, banco conceitual e aplicações reais
tutor_fuzzy/jogo/           fases, estrelas e dicas do Desafio do controlador
tutor_fuzzy/controle/       plantas, controladores (nebuloso, PI, liga-desliga) e simulação
tutor_fuzzy/explicacao/     textos offline e verificador de números
tutor_fuzzy/llm/            provedores, prompts, base de conhecimento e gerador de exemplos
tutor_fuzzy/checkpoints.py  checkpoints rodados pela página Validação da IA
tutor_fuzzy/ui/             gráficos Plotly, configuração da IA, chat e registro de validação
tests/                      checkpoints de precisão (ver docs/checkpoints.md)
```

## Precisão técnica

Os resultados são conferidos contra exemplos resolvidos à mão, o exercício de inferência dos
slides da disciplina, resultados analíticos, o código do EC3 e o scikit-fuzzy. A lista
completa está em [docs/checkpoints.md](docs/checkpoints.md), e o mapa de cada exigência do
enunciado para o app está em [docs/projeto.md](docs/projeto.md).

As definições seguem os slides do prof. Walmir Caminhas e o livro-texto (Jang, Sun e Mizutani,
*Neuro-Fuzzy and Soft Computing*). A ordem dos parâmetros das funções de pertinência é a do
Fuzzy Logic Toolbox do MATLAB, usada nas aulas.

## Uso de IA no desenvolvimento

O código foi desenvolvido com o auxílio do Claude Code (Anthropic). A validação do conteúdo,
a narração do vídeo e a revisão final são do autor.
