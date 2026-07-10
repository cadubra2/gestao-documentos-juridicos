import pdfplumber

def extrair_texto(caminho_pdf: str) -> str:
    texto = []
    with pdfplumber.open(caminho_pdf) as pdf:
        for pagina in pdf.pages:
            conteudo = pagina.extract_text()
            if conteudo:
                texto.append(conteudo)
    return "\n".join(texto)
