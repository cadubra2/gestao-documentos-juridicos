import sqlite3
from datetime import datetime
from .config import DB_PATH


def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS documentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_arquivo TEXT NOT NULL,
            tema TEXT NOT NULL DEFAULT 'Sem_Classificacao',
            resumo TEXT DEFAULT '',
            texto_extraido TEXT DEFAULT '',
            erro TEXT DEFAULT '',
            status TEXT DEFAULT 'pendente',
            caminho_relativo TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            concluido_em TIMESTAMP
        );
    """)
    conn.commit()
    conn.close()
