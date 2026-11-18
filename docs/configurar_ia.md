# Como ligar a IA (Gemini) no Tutor Fuzzy

O app funciona sem nenhuma chave (modo offline). Para as explicações e o tutor usarem um modelo de
linguagem de verdade, o provedor recomendado é o **Gemini**, porque a chave do Google AI Studio é
gratuita.

> Assinaturas como o Gemini (plano universitário) e o Claude Pro dão acesso aos aplicativos de
> chat, mas **não incluem chave de API**. A chave de API é uma senha que permite a um programa (o
> app) usar o modelo. Ela é criada à parte, no site do provedor.

## 1. Criar a chave (uma vez, 2 minutos)

1. Acesse <https://aistudio.google.com/apikey> com a sua conta Google. Se a conta da
   universidade não tiver acesso ao AI Studio (algumas instituições bloqueiam), use uma conta
   pessoal do Gmail.
2. Aceite os termos, se aparecerem.
3. Clique em **Create API key** (Criar chave de API). Se pedir um projeto, deixe o Google criar um.
4. Copie a chave (começa com `AIza...`).

Cuidados: a chave é pessoal. Não cole a chave em conversas, no código ou no GitHub. Se ela vazar,
apague-a no mesmo site e crie outra.

## 2. Testar no seu computador (opcional)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Na barra lateral, em **Inteligência artificial**, escolha **Gemini (Google)** e cole a chave no
campo **Chave de API**. Ela fica só naquela sessão do navegador. Para não ter que colar toda vez,
crie o arquivo `.streamlit/secrets.toml` (o git ignora esse arquivo) com:

```toml
GEMINI_API_KEY = "cole-sua-chave-aqui"
```

## 3. Publicar no Streamlit Community Cloud (gratuito)

1. Acesse <https://share.streamlit.io> e entre com a sua conta do GitHub.
2. Clique em **Create app** e escolha **Deploy a public app from GitHub**.
3. Repositório `leomarql/Trabalho-Final---Sistemas-Nebulosos`, branch `main`, arquivo `app.py`.
4. Antes de publicar, abra **Advanced settings** e, em **Secrets**, cole:

   ```toml
   GEMINI_API_KEY = "cole-sua-chave-aqui"
   ```

5. Clique em **Deploy**. Em alguns minutos o app ganha um endereço público
   (`https://<nome>.streamlit.app`) que você pode mandar para o professor.

Com o segredo configurado, o app já abre com o Gemini selecionado. Quem acessar o link usa a sua
chave, dentro do limite gratuito do Google; se o limite estourar, o app avisa e o modo offline
continua funcionando.

## Modelo usado

O padrão é `gemini-3.8-flash`, que está no plano gratuito do Google AI Studio. Se esse modelo não
estiver liberado para a sua chave, o app tenta sozinho `gemini-3.6-flash` e depois
`gemini-3.5-flash-lite`, e avisa qual respondeu. O mesmo vale quando o Google responde que o
modelo está sobrecarregado (erro 503) ou que o limite gratuito acabou (erro 429): o app espera um
pouco, tenta de novo e passa para o próximo modelo. Só se todos falharem é que a resposta vem do
modo offline, com um aviso em português. Se nenhum funcionar, a mensagem de erro lista os
modelos que a sua chave pode usar. O campo **Modelo** da barra lateral é uma lista: o padrão já vem
escolhido, os modelos liberados para a sua chave aparecem nela, e a opção "Outro" deixa digitar um
nome. Cada chamada tem um limite de 30 s sem resposta e a pergunta inteira, de 75 s; passou disso,
o app avisa e responde pelo modo offline.

Os modelos 2.5 (por exemplo `gemini-2.5-flash`) só atendem quem já os usava antes, e o apelido
`gemini-flash-latest` nem sempre funciona com chaves novas. Por isso não são o padrão.
