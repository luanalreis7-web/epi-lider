"""Login e perfis. Senhas NUNCA em texto puro: PBKDF2-SHA256 com salt."""
import hashlib
import hmac
import secrets
import sqlite3

import config
from src import validacao
from src.database import consultar, transacao
from src.erros import ErroNegocio


def gerar_hash_senha(senha: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt.encode("utf-8"),
        config.ITERACOES_HASH_SENHA,
    ).hex()


def _validar_senha(senha: str) -> None:
    if len(senha) < config.TAMANHO_MINIMO_SENHA:
        raise ValueError(
            f"A senha deve ter pelo menos {config.TAMANHO_MINIMO_SENHA} caracteres."
        )


def criar_usuario(login: str, senha: str, perfil: str) -> int:
    login = validacao.validar_texto(login, "Login", 3, 30).lower()
    perfil = validacao.validar_opcao(perfil, config.PERFIS_VALIDOS, "Perfil")
    _validar_senha(senha)
    salt: str = secrets.token_hex(16)
    try:
        with transacao() as con:
            cursor = con.execute(
                "INSERT INTO usuarios (login, senha_hash, salt, perfil) VALUES (?,?,?,?)",
                (login, gerar_hash_senha(senha, salt), salt, perfil),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError:
        raise ErroNegocio(f"O login '{login}' já existe.") from None


def autenticar(login: str, senha: str) -> str | None:
    """Retorna o perfil se o login for válido, senão None."""
    linhas = consultar("SELECT * FROM usuarios WHERE login = ?", (login.strip().lower(),))
    if not linhas:
        return None
    usuario = linhas[0]
    esperado: str = gerar_hash_senha(senha, usuario["salt"])
    if hmac.compare_digest(esperado, usuario["senha_hash"]):
        return str(usuario["perfil"])
    return None


def alterar_senha(login: str, senha_atual: str, nova_senha: str) -> None:
    if autenticar(login, senha_atual) is None:
        raise ErroNegocio("Senha atual incorreta.")
    _validar_senha(nova_senha)
    salt: str = secrets.token_hex(16)
    with transacao() as con:
        con.execute(
            "UPDATE usuarios SET senha_hash = ?, salt = ? WHERE login = ?",
            (gerar_hash_senha(nova_senha, salt), salt, login.strip().lower()),
        )


def listar_usuarios() -> list[dict]:
    return [dict(l) for l in consultar("SELECT login, perfil FROM usuarios ORDER BY login")]


def garantir_admin_padrao() -> bool:
    """Cria o administrador inicial se não houver usuários. Retorna True se criou."""
    if consultar("SELECT 1 FROM usuarios LIMIT 1"):
        return False
    criar_usuario(config.LOGIN_ADMIN_PADRAO, config.SENHA_ADMIN_PADRAO, config.PERFIL_ADMIN)
    return True


def tem_permissao(perfil: str, permissao: str) -> bool:
    return permissao in config.PERMISSOES.get(perfil, set())
