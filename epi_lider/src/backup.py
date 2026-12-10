"""Backup automático do banco de dados (usa a API de backup do SQLite)."""
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

import config


def fazer_backup() -> Path:
    config.PASTA_BACKUP.mkdir(parents=True, exist_ok=True)
    destino: Path = config.PASTA_BACKUP / f"epi_{datetime.now():%Y%m%d_%H%M%S}.db"
    origem = sqlite3.connect(config.CAMINHO_BANCO)
    copia = sqlite3.connect(destino)
    try:
        origem.backup(copia)
    finally:
        copia.close()
        origem.close()
    _limpar_antigos()
    return destino


def listar_backups() -> list[Path]:
    return sorted(config.PASTA_BACKUP.glob("epi_*.db"))


def _limpar_antigos() -> None:
    arquivos: list[Path] = listar_backups()
    for antigo in arquivos[:-config.MAX_BACKUPS_MANTIDOS]:
        antigo.unlink()


def restaurar_backup(caminho: Path) -> None:
    """Substitui o banco atual pelo conteúdo do backup informado."""
    origem = sqlite3.connect(caminho)
    destino = sqlite3.connect(config.CAMINHO_BANCO)
    try:
        origem.backup(destino)
    finally:
        destino.close()
        origem.close()


def iniciar_backup_automatico() -> threading.Event:
    """Roda um backup a cada INTERVALO_BACKUP_MINUTOS em segundo plano.

    Devolve um Event: chame `.set()` para parar a rotina ao encerrar o programa.
    """
    parar = threading.Event()

    def _rotina() -> None:
        while not parar.wait(config.INTERVALO_BACKUP_MINUTOS * 60):
            try:
                fazer_backup()
            except (OSError, sqlite3.Error):
                pass  # tenta de novo no próximo ciclo

    threading.Thread(target=_rotina, daemon=True).start()
    return parar
