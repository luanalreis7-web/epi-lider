"""Ponto de entrada do sistema de EPIs.

Uso:
    python main.py          # inicia o sistema
    python main.py --demo   # carrega dados de exemplo antes de iniciar
"""
import sqlite3
import sys

from src import auth, backup, dados_exemplo, database, interface


def main() -> None:
    database.inicializar_banco()
    if auth.garantir_admin_padrao():
        print("Primeiro acesso: login 'admin', senha 'admin123' (troque após entrar).")
    if "--demo" in sys.argv:
        dados_exemplo.popular()

    try:
        backup.fazer_backup()  # backup ao iniciar
    except (OSError, sqlite3.Error) as erro:
        print(f"Aviso: backup inicial falhou ({erro}).")
    parar_backup = backup.iniciar_backup_automatico()

    try:
        sessao = interface.tela_login()
        if sessao is not None:
            interface.menu_principal(*sessao)
    except (KeyboardInterrupt, EOFError):
        print("\nEncerrando...")
    finally:
        parar_backup.set()
        try:
            backup.fazer_backup()  # backup ao sair
        except (OSError, sqlite3.Error):
            pass


if __name__ == "__main__":
    main()
