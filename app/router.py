import shutil
from pathlib import Path
from datetime import datetime
from .config import PENDENTES, CONCLUIDOS
from .db import get_connection

TEMAS_VALIDOS = [
    "Trabalhista", "Penal", "Civil", "Tributário",
    "Empresarial", "Família", "Consumidor",
    "Regulatório", "Administrativo", "Outro",
    "Sem_Classificacao",
]


def listar_pendentes() -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM documentos WHERE status = 'pendente' ORDER BY criado_em DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def listar_concluidos() -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM documentos WHERE status = 'concluido' ORDER BY concluido_em DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def obter_documento(id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM documentos WHERE id = ?", (id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def concluir_documento(id: int) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM documentos WHERE id = ? AND status = 'pendente'", (id,)
    ).fetchone()
    if not row:
        conn.close()
        return False

    nome = row["nome_arquivo"]
    tema = row["tema"]
    origem = PENDENTES / tema / nome
    destino = CONCLUIDOS / tema / nome
    destino.parent.mkdir(parents=True, exist_ok=True)

    if origem.exists():
        shutil.move(str(origem), str(destino))

    conn.execute(
        """UPDATE documentos
           SET status = 'concluido', concluido_em = ?, caminho_relativo = ?
           WHERE id = ?""",
        (datetime.now(), f"03_Concluidos/{tema}/{nome}", id),
    )
    conn.commit()
    conn.close()
    return True


def reclassificar_documento(id: int, novo_tema: str) -> bool:
    if novo_tema not in TEMAS_VALIDOS:
        return False

    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM documentos WHERE id = ? AND status = 'pendente'", (id,)
    ).fetchone()
    if not row:
        conn.close()
        return False

    tema_antigo = row["tema"]
    nome = row["nome_arquivo"]
    origem = PENDENTES / tema_antigo / nome

    if not origem.exists():
        conn.close()
        return False

    destino = PENDENTES / novo_tema / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(origem), str(destino))

    conn.execute(
        """UPDATE documentos
           SET tema = ?, erro = '', caminho_relativo = ?
           WHERE id = ?""",
        (novo_tema, f"02_Pendentes/{novo_tema}/{nome}", id),
    )
    conn.commit()
    conn.close()
    return True
