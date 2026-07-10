import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PASTA_RAIZ = Path(__file__).resolve().parent.parent / "dados"
CAIXA_ENTRADA = PASTA_RAIZ / "01_Caixa_de_Entrada"
PENDENTES = PASTA_RAIZ / "02_Pendentes"
CONCLUIDOS = PASTA_RAIZ / "03_Concluidos"
DB_PATH = PASTA_RAIZ / "documentos.db"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MODELO_GEMINI = "models/gemini-2.0-flash"
