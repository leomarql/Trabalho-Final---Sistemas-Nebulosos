"""Gera docs/entrega/relatorio.pdf a partir de docs/entrega/relatorio.md, em formato de artigo:
capa, sumário com o número das páginas e texto; Referências e Apêndices em página nova.

Requisitos: pandoc, um navegador Chromium (Chrome, Edge ou Chromium) e, para os números de página
do sumário, o pdftotext (poppler). Se o navegador não estiver no PATH, indique o executável na
variável CHROME.
Uso, na raiz do repositório:  python docs/entrega/pdf/gerar_pdf.py
"""
import html as html_mod
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

PASTA = pathlib.Path(__file__).resolve().parent
ENTREGA = PASTA.parent
PDF = ENTREGA / "relatorio.pdf"
NAVEGADORES = ["chromium", "chromium-browser", "google-chrome", "chrome", "msedge",
               r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def navegador() -> str:
    for n in [os.environ.get("CHROME")] + NAVEGADORES:
        if n and (shutil.which(n) or pathlib.Path(n).exists()):
            return shutil.which(n) or n
    raise SystemExit("Chromium não encontrado: defina a variável CHROME com o caminho do executável")


def imprimir(html: pathlib.Path):
    subprocess.run([navegador(), "--headless", "--no-sandbox", "--disable-gpu",
                    "--no-pdf-header-footer", f"--print-to-pdf={PDF}", html.as_uri()],
                   check=True, capture_output=True)


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def paginas_dos_titulos(titulos: list[str]) -> dict[str, int]:
    """Página em que cada título aparece pela primeira vez no PDF, depois do sumário."""
    if not shutil.which("pdftotext"):
        return {}
    texto = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True,
                           text=True, check=True).stdout
    paginas = texto.split("\f")
    achados, inicio = {}, 2  # a página 1 é a capa e a 2 é o sumário
    for t in titulos:
        alvo = _norm(t)
        for i in range(inicio, len(paginas)):
            linhas = [_norm(l) for l in paginas[i].splitlines()]
            if any(l == alvo or l.startswith(alvo) for l in linhas):
                achados[t] = i + 1
                inicio = i
                break
    return achados


with tempfile.TemporaryDirectory() as tmp:
    html = pathlib.Path(tmp) / "relatorio.html"
    subprocess.run(["pandoc", str(ENTREGA / "relatorio.md"), "-s", "--mathml", "--embed-resources",
                    "--toc", "--toc-depth=2", f"--template={PASTA / 'modelo.html'}",
                    f"--resource-path={ENTREGA}", f"--css={PASTA / 'estilo.css'}",
                    "-o", str(html)], check=True)
    imprimir(html)
    # 2ª passada: põe o número da página de cada seção no sumário (o sumário não muda de tamanho)
    fonte = html.read_text(encoding="utf-8")
    sumario = re.search(r'<nav id="TOC".*?</nav>', fonte, re.S).group(0)
    titulos = [html_mod.unescape(re.sub(r"<[^>]+>", "", t))
               for t in re.findall(r'<a href="#[^"]+"[^>]*>(.*?)</a>', sumario, re.S)]
    pags = paginas_dos_titulos(titulos)
    if pags:
        def com_pagina(m):
            t = html_mod.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
            return (f'{m.group(1)}<span class="tit">{m.group(2)}</span>'
                    f'<span class="pag">{pags.get(t, "")}</span></a>')
        novo = re.sub(r'(<a href="#[^"]+"[^>]*>)(.*?)</a>', com_pagina, sumario, flags=re.S)
        html.write_text(fonte.replace(sumario, novo), encoding="utf-8")
        imprimir(html)
print("gerado:", PDF)
