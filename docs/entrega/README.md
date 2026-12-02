# Entrega final

| Arquivo | O que é | Situação |
|---|---|---|
| [relatorio.md](relatorio.md) / [relatorio.pdf](relatorio.pdf) | relatório final | pronto para entrega |
| [roteiro_video.md](roteiro_video.md) | roteiro do vídeo narrado, cena por cena | gravado: <https://youtu.be/RpNpgKihbyE> (7 min 30 s) |
| [../publicar.md](../publicar.md) | passo a passo da publicação no Streamlit Cloud | pronto |
| `figuras/` | telas do app usadas no relatório | prontas |

Para gerar o PDF de novo (formato de artigo: capa, sumário com páginas, texto) depois de editar o `relatorio.md` (precisa do pandoc, do pdftotext e do Chrome, Edge
ou Chromium; se o navegador não for achado, indique o executável na variável `CHROME`):

```bash
python docs/entrega/pdf/gerar_pdf.py
```

Ou peça ao Claude Code: "gere de novo docs/entrega/relatorio.pdf com docs/entrega/pdf/gerar_pdf.py".
