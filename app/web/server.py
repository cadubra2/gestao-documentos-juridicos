import shutil
import uuid
from pathlib import Path
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from app.router import (
    listar_pendentes,
    listar_concluidos,
    obter_documento,
    concluir_documento,
    reclassificar_documento,
    TEMAS_VALIDOS,
)
from app.config import CAIXA_ENTRADA, PENDENTES, CONCLUIDOS
from app.db import get_connection, init_db
from app.pdf_processor import extrair_texto
from app.ai_client import classificar_documento

app = FastAPI(title="Gestão de Documentos Jurídicos")

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.on_event("startup")
def startup():
    init_db()
    CAIXA_ENTRADA.mkdir(parents=True, exist_ok=True)
    PENDENTES.mkdir(parents=True, exist_ok=True)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/documentos")
def api_documentos():
    return listar_pendentes()


@app.get("/concluidos")
def api_concluidos():
    return listar_concluidos()


@app.get("/documento/{id}")
def api_documento(id: int):
    doc = obter_documento(id)
    if not doc:
        return JSONResponse({"erro": "Documento não encontrado"}, status_code=404)
    return doc


@app.get("/documento/{id}/pdf")
def api_pdf(id: int):
    doc = obter_documento(id)
    if not doc:
        return JSONResponse({"erro": "Documento não encontrado"}, status_code=404)

    if doc["status"] == "pendente":
        caminho = PENDENTES / doc["tema"] / doc["nome_arquivo"]
    else:
        caminho = CONCLUIDOS / doc["tema"] / doc["nome_arquivo"]

    if not caminho.exists():
        return JSONResponse({"erro": "Arquivo não encontrado"}, status_code=404)

    return FileResponse(str(caminho), media_type="application/pdf")


@app.get("/documento/{id}/view", response_class=HTMLResponse)
def view_documento(request: Request, id: int):
    doc = obter_documento(id)
    if not doc:
        return HTMLResponse("Documento não encontrado", status_code=404)
    return templates.TemplateResponse(request, "viewer.html", {"doc": doc})


@app.post("/documento/{id}/concluir")
def api_concluir(id: int):
    ok = concluir_documento(id)
    if not ok:
        return JSONResponse(
            {"erro": "Documento não encontrado ou já concluído"}, status_code=400
        )
    return JSONResponse({"ok": True})


@app.post("/documento/{id}/reclassificar")
def api_reclassificar(id: int, tema: str = Form(...)):
    if tema not in TEMAS_VALIDOS:
        return JSONResponse(
            {"erro": f"Tema inválido. Temas: {', '.join(TEMAS_VALIDOS)}"},
            status_code=400,
        )
    ok = reclassificar_documento(id, tema)
    if not ok:
        return JSONResponse(
            {"erro": "Não foi possível reclassificar."},
            status_code=400,
        )
    return JSONResponse({"ok": True, "tema": tema})


@app.post("/upload")
async def upload_documento(
    arquivo: UploadFile = File(...),
    tema: str = Form("auto"),
):
    if not arquivo.filename.lower().endswith(".pdf"):
        return JSONResponse(
            {"erro": "Apenas arquivos PDF são aceitos."}, status_code=400
        )

    nome_original = arquivo.filename
    nome_unico = f"{uuid.uuid4().hex}_{nome_original}"

    temp_path = CAIXA_ENTRADA / nome_unico
    with open(str(temp_path), "wb") as f:
        f.write(await arquivo.read())

    try:
        texto = extrair_texto(str(temp_path))
    except Exception as e:
        texto = ""

    if tema == "auto":
        resultado = classificar_documento(texto) if texto else {}
        tema_final = resultado.get("tema", "Sem_Classificacao")
        resumo = resultado.get("resumo", "")
        erro = resultado.get("erro", "")
    else:
        tema_final = tema
        resumo = "Classificado manualmente pelo usuário."
        erro = ""

    destino = PENDENTES / tema_final / nome_original
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(temp_path), str(destino))

    conn = get_connection()
    conn.execute(
        """INSERT INTO documentos
           (nome_arquivo, tema, resumo, texto_extraido, erro, caminho_relativo)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            nome_original,
            tema_final,
            resumo,
            texto[:5000],
            erro,
            f"02_Pendentes/{tema_final}/{nome_original}",
        ),
    )
    conn.commit()
    doc_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()

    return JSONResponse({
        "ok": True,
        "id": doc_id,
        "nome": nome_original,
        "tema": tema_final,
        "erro": erro,
    })
