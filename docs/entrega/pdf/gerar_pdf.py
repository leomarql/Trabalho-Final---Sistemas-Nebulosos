"""Gera docs/entrega/relatorio.pdf a partir de docs/entrega/relatorio.md.

Requisitos: pandoc e um navegador Chromium (Chrome, Edge ou Chromium). Se ele não estiver no PATH,
indique o executável na variável CHROME.
Uso, na raiz do repositório:  python docs/entrega/pdf/gerar_pdf.py
"""
import os
import pathlib
import shutil
import subprocess
import tempfile

PASTA = pathlib.Path(__file__).resolve().parent
ENTREGA = PASTA.parent
NAVEGADORES = ["chromium", "chromium-browser", "google-chrome", "chrome", "msedge",
               r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def navegador() -> str:
    for n in [os.environ.get("CHROME")] + NAVEGADORES:
        if n and (shutil.which(n) or pathlib.Path(n).exists()):
            return shutil.which(n) or n
    raise SystemExit("Chromium não encontrado: defina a variável CHROME com o caminho do executável")


with tempfile.TemporaryDirectory() as tmp:
    html = pathlib.Path(tmp) / "relatorio.html"
    subprocess.run(["pandoc", str(ENTREGA / "relatorio.md"), "-s", "--mathml", "--embed-resources",
                    f"--resource-path={ENTREGA}", f"--css={PASTA / 'estilo.css'}",
                    "-o", str(html)], check=True)
    subprocess.run([navegador(), "--headless", "--no-sandbox", "--disable-gpu",
                    "--no-pdf-header-footer", f"--print-to-pdf={ENTREGA / 'relatorio.pdf'}",
                    html.as_uri()], check=True, capture_output=True)
print("gerado:", ENTREGA / "relatorio.pdf")
