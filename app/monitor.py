import time
import shutil
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from .config import CAIXA_ENTRADA, PENDENTES
from .pdf_processor import extrair_texto
from .ai_client import classificar_documento
from .db import get_connection, init_db


class DocumentoHandler(FileSystemEventHandler):
    arquivos_processando = set()

    def _processar(self, caminho: Path):
        if caminho.suffix.lower() != ".pdf":
            return

        caminho_str = str(caminho.resolve())
        if caminho_str in self.arquivos_processando:
            return
        self.arquivos_processando.add(caminho_str)

        try:
            time.sleep(1.5)

            if not caminho.exists():
                return

            print(f"[PROCESSANDO] {caminho.name}...")

            texto = extrair_texto(str(caminho))

            resultado = classificar_documento(texto)
            tema = resultado.get("tema", "Sem_Classificacao")
            resumo = resultado.get("resumo", "")
            erro = resultado.get("erro", "")

            destino = PENDENTES / tema / caminho.name
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(caminho), str(destino))

            conn = get_connection()
            conn.execute(
                """INSERT INTO documentos
                   (nome_arquivo, tema, resumo, texto_extraido, erro, caminho_relativo)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    caminho.name,
                    tema,
                    resumo,
                    texto[:5000],
                    erro,
                    f"02_Pendentes/{tema}/{caminho.name}",
                ),
            )
            conn.commit()
            conn.close()

            if erro:
                print(f"[AVISO] {caminho.name} → {tema} (com erro: {erro})")
            else:
                print(f"[OK] {caminho.name} → {tema}")

        except Exception as e:
            try:
                destino = PENDENTES / "Sem_Classificacao" / caminho.name
                destino.parent.mkdir(parents=True, exist_ok=True)
                if caminho.exists():
                    shutil.move(str(caminho), str(destino))

                conn = get_connection()
                conn.execute(
                    """INSERT INTO documentos
                       (nome_arquivo, tema, resumo, erro, caminho_relativo)
                       VALUES (?, 'Sem_Classificacao', '', ?, ?)""",
                    (
                        caminho.name,
                        f"Erro ao processar: {e}",
                        f"02_Pendentes/Sem_Classificacao/{caminho.name}",
                    ),
                )
                conn.commit()
                conn.close()

                print(f"[ERRO] {caminho.name}: {e}")
            except Exception as e2:
                print(f"[ERRO FATAL] {caminho.name}: falha ao salvar erro: {e2}")

        finally:
            self.arquivos_processando.discard(caminho_str)

    def on_created(self, event):
        if not event.is_directory:
            self._processar(Path(event.src_path))

    def on_modified(self, event):
        if not event.is_directory:
            self._processar(Path(event.src_path))


def iniciar_monitor():
    init_db()
    CAIXA_ENTRADA.mkdir(parents=True, exist_ok=True)
    PENDENTES.mkdir(parents=True, exist_ok=True)

    handler = DocumentoHandler()
    observer = Observer()
    observer.schedule(handler, str(CAIXA_ENTRADA), recursive=False)
    observer.start()

    print(f"Monitorando: {CAIXA_ENTRADA}")
    print("Aguardando PDFs...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    iniciar_monitor()
