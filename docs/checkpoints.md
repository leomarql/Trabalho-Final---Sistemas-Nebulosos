# Checkpoints de precisão técnica

O enunciado pede "checkpoints críticos" que comparem o que o sistema produz com fontes
acadêmicas. No Tutor Fuzzy isso é feito em duas camadas:

1. **O cálculo** é conferido por testes automáticos (`pytest`) contra exemplos resolvidos à
   mão, o exercício dos slides da disciplina, resultados analíticos e uma implementação
   independente (scikit-fuzzy).
2. **O texto** das explicações passa por um verificador que aponta qualquer número citado
   que não esteja no resultado do cálculo ou na definição do sistema
   (`tutor_fuzzy/explicacao/verificacao.py`). O mesmo verificador será aplicado às respostas
   do modelo de linguagem.

Para rodar: `pip install -r requirements-dev.txt` e depois `pytest`.

## Tabela de checkpoints

| # | O que é conferido | Fonte | Valor esperado | Teste |
|---|---|---|---|---|
| 1 | trimf(x, [3 4 5]) e trapmf(x, [2 3 7 9]) em pontos escolhidos | slides "Conjuntos Nebulosos" (exemplos do MATLAB), conta à mão | ex.: trimf(3,5) = 0,5; trapmf(8) = 0,5 | `test_pertinencia.py` |
| 2 | gaussmf, gbellmf e sigmf em pontos notáveis | definição das funções | gauss em c ± σ = e^(−1/2); sino em c ± a = 0,5; sigmoide em c = 0,5 | `test_pertinencia.py` |
| 3 | As 5 funções de pertinência em 2.801 pontos | scikit-fuzzy | diferença < 1e-12 | `test_pertinencia.py` |
| 4 | Axiomas t1–t4 das 4 t-normas e s1–s4 das 4 s-normas | slides "Conjuntos Nebulosos" | valem em toda a grade 11 × 11 × 11 | `test_operadores.py` |
| 5 | Leis de De Morgan para os 4 pares duais | slides (exercício teórico) | 1 − T(a,b) = S(1−a, 1−b) | `test_operadores.py` |
| 6 | Complementos de Sugeno e Yager: axiomas n1, n2 e involução | slides (exercício teórico) | N(N(a)) = a | `test_operadores.py` |
| 7 | Ordem drástico ≤ limitado ≤ produto ≤ mínimo (e o dual para s-normas) | Jang, cap. 2 | vale em toda a grade | `test_operadores.py` |
| 8 | Suporte, núcleo, α-corte e convexidade de um trapézio | definição | α=0,5 → [3; 7] | `test_operadores.py` |
| 9 | **Exercício dos slides de inferência** (A1, A2, B1, B2, A′ discretos) | slides "Relação e Inferência Nebulosa" | w = (0,5; 0,5), B′ = 0,5/y1 + 0,5/y2 | `test_relacoes.py` |
| 10 | Composição max-min e max-produto | conta à mão | matriz 2 × 3 | `test_relacoes.py` |
| 11 | Centroide de triângulo, de trapézio simétrico e bissetriz de rampa | geometria | (a+b+c)/3; centro; 10 − √50 | `test_defuzzificacao.py` |
| 12 | Os 5 métodos de defuzzificação num conjunto irregular | scikit-fuzzy | diferença < 0,002 | `test_defuzzificacao.py` |
| 13 | Gorjeta (comida 6,5; serviço 9,8): graus de cada termo e de cada regra | conta à mão | regras = (0; 0,04; 0,96) | `test_sistemas.py` |
| 14 | Gorjeta em 6 pontos de entrada | scikit-fuzzy `control` | diferença < 0,02 | `test_sistemas.py` |
| 15 | Climatização Mamdani (27 °C; 60 %) com mínimo e com produto/Larsen | conta à mão | regras = (0; 0; 0,2; 0,2; 0; 0,5) | `test_sistemas.py` |
| 16 | Controlador do EC3 em 41 valores de erro | código do EC3 | diferença < 1e-9 | `test_sistemas.py` |
| 17 | Sugeno de 1ª ordem com 2 regras (x = 5) | conta à mão | y = 5,25 | `test_sistemas.py` |
| 18 | Climatização Sugeno (27 °C; 60 %) | conta à mão | y = 50,2 / 0,7 = 71,71 | `test_sistemas.py` |
| 19 | Simulação do EC3: IAE dos controladores integral (ke 0,1; ks 0,1) e P (ke 0,5; ks 0,3 e 0,5) | `ec3/resultados/parte2_resultados.json` | 188,627; 375,232; 571,390 | `test_controle.py` |
| 20 | Tanque: nível de equilíbrio e ganho estático do processo do EC3 | modelo físico, y = 20(u − u³) | h = (q·u/c)² | `test_controle.py` |
| 21 | Gerador: sistemas da IA com erro são rejeitados e os erros voltam ao modelo | caso construído | 2 tentativas, a 1ª rejeitada | `test_gerador.py` |
| 22 | Explicações offline citam só números calculados | verificador | nenhum número sem respaldo | `test_explicacao.py` |
| 23 | Quiz: resposta de cada questão sorteada (12 geradores × 150 sementes) refeita por fórmula direta, sem o núcleo; α-corte conferido com o α-corte numérico | fórmulas dos slides | diferença ≤ 10⁻⁹ (α-corte ≤ 0,002) | `test_quiz.py` |
| 24 | Quiz: a explicação de cada questão cita a resposta e só números da própria questão; a correção aceita a resposta em duas casas e rejeita erro de 0,05 | verificador | nenhum número sem respaldo | `test_quiz.py` |
| 25 | Verificador pega números inventados | caso construído | aponta "0,97" e "21,3" | `test_explicacao.py` |
| 26 | Os 8 checkpoints da página Validação da IA, rodados pelo próprio app | casos 1, 9, 11, 13, 15, 17, 18 e 19 | todos conferem | `test_checkpoints_app.py` |
| 27 | Respostas da IA entram no registro de validação; respostas offline não entram | caso construído | origem, modelo e pedido registrados | `test_chat.py`, `test_validacao.py` |
| 28 | Jogo: metas de cada fase calibradas por simulação (fase 1 só dá estrela com os sinais certos; tabela clássica resolve a fase 2; ganhos iniciais perdem para o PI e ajuste vence; vazamento piora o PI) | simulação do tanque | estrelas esperadas por configuração | `test_jogo.py` |
| 29 | Publicação: com `GEMINI_API_KEY` nos Secrets o app abre no Gemini sem mostrar a chave; sem Secrets abre offline; nenhuma chave no repositório; dependências com versão fixa | caso construído | Gemini / offline / nenhuma chave | `test_publicacao.py` |

## Referências das aplicações reais

Conferidas em 18/11/2026. Cada cartão da página tem o link para a fonte.

| Aplicação | Fonte conferida |
|---|---|
| Mamdani e Assilian (1975) | Crossref, [10.1016/S0020-7373(75)80002-2](https://doi.org/10.1016/S0020-7373(75)80002-2) |
| Forno de cimento (FLSmidth) | Holmblad e Østergaard (1982), p. 389–399, conforme a [Scholarpedia](http://www.scholarpedia.org/article/Fuzzy_control); comercial desde 1980, conforme a [patente US 4.910.684](https://patents.google.com/patent/US4910684A/en) |
| Metrô de Sendai | Yasunobu e Miyamoto (1985), p. 1–18; ±10 cm e metade das trocas de posição em simulação, conforme [Yasunobu, Miyamoto e Ihara (1983)](https://www.jstage.jst.go.jp/article/sicetr1965/19/11/19_11_873/_article/-char/en) |
| Takagi e Sugeno (1985) | Crossref, [10.1109/TSMC.1985.6313399](https://doi.org/10.1109/TSMC.1985.6313399) |
| ANFIS (1993) | Crossref, [10.1109/21.256541](https://doi.org/10.1109/21.256541) |
| Produtos de consumo | primeiro produto em 1987, conforme a [Scholarpedia](http://www.scholarpedia.org/article/Fuzzy_control) |

## Diferenças conhecidas em relação ao MATLAB

* **Menor e maior dos máximos (SOM e LOM):** aqui seguem a definição do livro (menor e maior
  valor de y com pertinência máxima). O MATLAB escolhe pelo menor e maior **valor absoluto**,
  o que só muda o resultado quando o platô do máximo atravessa o zero.
* **Centroide:** usa a soma discreta Σ y μ(y) / Σ μ(y), como a função `defuzz` do MATLAB. O
  scikit-fuzzy integra trecho a trecho; com 1.001 pontos a diferença fica abaixo de 0,02.
* **Nenhuma regra ativa:** no Mamdani a saída é o meio do universo (como o MATLAB) e um aviso
  aparece na tela; no Sugeno a média ponderada fica indefinida e o aviso explica o motivo.

## Validação humana

Feita em 01/12/2026 no app publicado: 8 pedidos à IA (gemini-3.6-flash) conferidos com o livro
de Jang e os slides. Resultado final: 7 corretas, 1 parcialmente correta, nenhuma incorreta. A
tabela está na Seção 6.3 do relatório ([entrega/relatorio.md](entrega/relatorio.md)) e os
registros em `entrega/validacao_ia_rodada1.csv` e `entrega/validacao_ia_rodada2.csv`. A validação
encontrou respostas cortadas pelo limite de tokens do Gemini, corrigidas no PR #12.
