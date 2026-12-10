"""Interface de terminal simples. Usa `rich` se instalado; senão, texto puro.

Dica de acessibilidade: em qualquer pergunta, digite 'cancelar' para voltar ao menu.
"""
import getpass
import sqlite3
from collections.abc import Callable
from datetime import date
from typing import TypeVar

import config
from src import (alertas, assinatura, auth, backup, dados_exemplo, estoque,
                 funcionarios, indicadores, ocorrencias, relatorios, validacao)
from src.erros import ErroNegocio, OperacaoCancelada

try:
    from rich.console import Console
    from rich.markup import escape
    from rich.table import Table
    CONSOLE: Console | None = Console()
except ImportError:  # funciona sem rich (texto simples)
    CONSOLE = None

T = TypeVar("T")
ESTILOS: dict[str, tuple[str, str]] = {
    "ok": ("green", "[OK] "), "erro": ("bold red", "[ERRO] "),
    "aviso": ("yellow", "[!] "), "info": ("cyan", ""), "titulo": ("bold blue", ""),
}


# --- Utilitários de tela --------------------------------------------------
def mensagem(texto: str, tipo: str = "info") -> None:
    estilo, prefixo = ESTILOS[tipo]
    if CONSOLE:
        CONSOLE.print(prefixo + texto, style=estilo, markup=False, highlight=False)
    else:
        print(prefixo + texto)


def titulo(texto: str) -> None:
    mensagem(f"\n=== {texto} ===", "titulo")


def tabela(nome: str, colunas: list[str], linhas: list[list[object]]) -> None:
    if not linhas:
        mensagem("Nenhum registro encontrado.", "aviso")
        return
    if CONSOLE:
        quadro = Table(title=nome)
        for coluna in colunas:
            quadro.add_column(coluna)
        for linha in linhas:
            quadro.add_row(*[escape(str(c)) for c in linha])
        CONSOLE.print(quadro)
    else:
        print(f"\n{nome}\n" + " | ".join(colunas) + "\n" + "-" * 60)
        for linha in linhas:
            print(" | ".join(str(c) for c in linha))


def moeda(valor: float) -> str:
    texto: str = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def percentual(valor: float) -> str:
    return f"{valor * 100:.1f}%"


# --- Leitura de entradas (sempre protegida contra valores inválidos) -------
def ler(rotulo: str, validador: Callable[..., T], *args: object) -> T:
    while True:
        bruto: str = input(f"{rotulo}: ").strip()
        if bruto.lower() == "cancelar":
            raise OperacaoCancelada
        try:
            return validador(bruto, *args)
        except ValueError as erro:
            mensagem(str(erro), "erro")


def ler_opcional(rotulo: str, validador: Callable[..., T], *args: object) -> T | None:
    while True:
        bruto: str = input(f"{rotulo} (Enter para pular): ").strip()
        if bruto.lower() == "cancelar":
            raise OperacaoCancelada
        if bruto == "":
            return None
        try:
            return validador(bruto, *args)
        except ValueError as erro:
            mensagem(str(erro), "erro")


def confirmar(pergunta: str) -> bool:
    return input(f"{pergunta} (s/n): ").strip().lower() in ("s", "sim")


def pausar() -> None:
    input("\nPressione Enter para continuar...")


def ler_mes(rotulo: str = "Mês (MM/AAAA)") -> str:
    mes = ler_opcional(rotulo, validacao.validar_mes)
    return mes or date.today().strftime("%Y-%m")


# --- Telas: EPIs ----------------------------------------------------------
def tela_listar_epis() -> None:
    linhas = [[e.id, e.nome, e.numero_ca, validacao.data_br(e.validade_ca),
               e.quantidade, moeda(e.custo_unitario)] for e in estoque.listar_epis()]
    tabela("EPIs em estoque", ["ID", "Nome", "CA", "Validade CA", "Qtd", "Custo un."], linhas)


def tela_cadastrar_epi() -> None:
    titulo("Cadastrar EPI")
    nome = ler("Nome do EPI", validacao.validar_texto, "Nome do EPI")
    ca = ler("Número do CA", validacao.validar_ca)
    validade = ler("Validade do CA (DD/MM/AAAA)", validacao.validar_data, "Validade do CA")
    qtd = ler("Quantidade inicial", validacao.validar_inteiro, "Quantidade", 0)
    custo = ler("Custo unitário (R$)", validacao.validar_decimal, "Custo unitário")
    epi_id = estoque.cadastrar_epi(nome, ca, validade, qtd, custo)
    mensagem(f"EPI cadastrado com ID {epi_id}.", "ok")


def tela_repor_estoque() -> None:
    titulo("Repor estoque")
    tela_listar_epis()
    epi_id = ler("ID do EPI", validacao.validar_inteiro, "ID", 1)
    qtd = ler("Quantidade recebida", validacao.validar_inteiro, "Quantidade", 1)
    novo_total = estoque.repor_estoque(epi_id, qtd)
    mensagem(f"Estoque atualizado: {novo_total} un.", "ok")


# --- Telas: funcionários e treinamentos -----------------------------------
def tela_listar_funcionarios() -> None:
    linhas = [[f.id, f.matricula, f.nome, f.setor] for f in funcionarios.listar_funcionarios()]
    tabela("Funcionários", ["ID", "Matrícula", "Nome", "Setor"], linhas)


def tela_cadastrar_funcionario() -> None:
    titulo("Cadastrar funcionário")
    nome = ler("Nome", validacao.validar_texto, "Nome")
    setor = ler(f"Setor ({', '.join(config.SETORES)})",
                validacao.validar_opcao, config.SETORES, "Setor")
    matricula = ler("Matrícula", validacao.validar_texto, "Matrícula", 1, 20)
    novo_id = funcionarios.cadastrar_funcionario(nome, setor, matricula)
    mensagem(f"Funcionário cadastrado com ID {novo_id}.", "ok")


def tela_registrar_treinamento() -> None:
    titulo("Registrar treinamento / reciclagem")
    matricula = ler("Matrícula", validacao.validar_texto, "Matrícula", 1, 20)
    pessoa = funcionarios.buscar_por_matricula(matricula)
    mensagem(f"Funcionário: {pessoa.nome} ({pessoa.setor})")
    norma = ler(f"Norma ({', '.join(config.NR_VALIDADE_DIAS)})",
                validacao.validar_opcao, list(config.NR_VALIDADE_DIAS), "Norma")
    data = ler("Data de realização (DD/MM/AAAA)", validacao.validar_data, "Data")
    validade = funcionarios.registrar_treinamento(pessoa.id, norma, data)
    mensagem(f"{norma} registrada. Válida até {validacao.data_br(validade)}.", "ok")


def tela_listar_treinamentos() -> None:
    linhas = [[t["nome"], t["setor"], t["norma"], validacao.data_br(t["data_realizacao"]),
               validacao.data_br(t["validade"])] for t in funcionarios.listar_treinamentos()]
    tabela("Treinamentos", ["Nome", "Setor", "Norma", "Realizado", "Validade"], linhas)


# --- Telas: entregas e assinatura -----------------------------------------
def tela_registrar_entrega() -> None:
    titulo("Registrar entrega de EPI (ficha digital)")
    matricula = ler("Matrícula do funcionário", validacao.validar_texto, "Matrícula", 1, 20)
    pessoa = funcionarios.buscar_por_matricula(matricula)
    mensagem(f"Funcionário: {pessoa.nome} ({pessoa.setor})")
    tela_listar_epis()
    epi_id = ler("ID do EPI", validacao.validar_inteiro, "ID do EPI", 1)
    epi = estoque.buscar_epi(epi_id)
    qtd = ler(f"Quantidade de '{epi.nome}'", validacao.validar_inteiro, "Quantidade",
              1, config.QUANTIDADE_MAXIMA_ENTREGA)
    mensagem("Assinatura: o funcionário deve digitar a PRÓPRIA matrícula para confirmar o recebimento.")
    if ler("Matrícula (assinatura)", validacao.validar_texto, "Matrícula", 1, 20) != pessoa.matricula:
        raise ErroNegocio("Assinatura não confere. Entrega cancelada.")
    entrega = assinatura.registrar_entrega(pessoa.id, epi_id, qtd)
    mensagem(f"Entrega #{entrega.id} registrada em {entrega.data_hora}.", "ok")
    mensagem(f"Assinatura SHA-256: {entrega.hash_assinatura}")


def tela_listar_entregas() -> None:
    linhas = [[e["id"], validacao.data_br(e["data_hora"]), e["funcionario"], e["epi"],
               e["quantidade"], e["hash_assinatura"][:16] + "..."]
              for e in assinatura.listar_entregas()]
    tabela("Últimas entregas", ["#", "Data", "Funcionário", "EPI", "Qtd", "Assinatura"], linhas)


def tela_verificar_integridade() -> None:
    titulo("Verificação de integridade das assinaturas")
    suspeitas = assinatura.verificar_cadeia()
    if suspeitas:
        mensagem("REGISTROS ADULTERADOS: " + ", ".join(f"#{i}" for i in suspeitas), "erro")
    else:
        mensagem("Todas as assinaturas estão íntegras.", "ok")


# --- Telas: ocorrências ---------------------------------------------------
def tela_registrar_ocorrencia() -> None:
    titulo("Registrar ocorrência")
    tipo = ler(f"Tipo ({', '.join(config.TIPOS_OCORRENCIA)})",
               validacao.validar_opcao, config.TIPOS_OCORRENCIA, "Tipo")
    matricula = ler("Matrícula do funcionário", validacao.validar_texto, "Matrícula", 1, 20)
    pessoa = funcionarios.buscar_por_matricula(matricula)
    epi_id: int | None = None
    qtd: int = 1
    if tipo in config.TIPOS_COM_CUSTO:
        tela_listar_epis()
        epi_id = ler("ID do EPI", validacao.validar_inteiro, "ID do EPI", 1)
        qtd = ler("Quantidade", validacao.validar_inteiro, "Quantidade", 1)
    descricao = ler("Descrição", validacao.validar_texto, "Descrição", 3, 300)
    novo_id = ocorrencias.registrar_ocorrencia(
        tipo, descricao, pessoa.id, epi_id=epi_id, quantidade=qtd)
    mensagem(f"Ocorrência #{novo_id} registrada no setor {pessoa.setor}.", "ok")


def tela_historico_ocorrencias() -> None:
    tipo = ler_opcional("Filtrar por tipo", validacao.validar_opcao,
                        config.TIPOS_OCORRENCIA, "Tipo")
    linhas = [[o["data"], o["setor"], o["tipo"], o["funcionario"], o["descricao"],
               moeda(o["custo_reposicao"])] for o in indicadores.historico_ocorrencias(tipo)]
    tabela("Histórico de ocorrências / CAT",
           ["Data", "Setor", "Tipo", "Funcionário", "Descrição", "Custo"], linhas)


# --- Telas: alertas, indicadores, relatórios ------------------------------
def tela_alertas() -> None:
    lista = alertas.todos_alertas()
    if not lista:
        mensagem("Nenhum alerta. Tudo em dia!", "ok")
        return
    tabela(f"Alertas ({len(lista)})", ["Nível", "Tipo", "Mensagem"],
           [[a.nivel, a.categoria, a.mensagem] for a in lista])


def tela_indicadores() -> None:
    titulo("Indicadores de prevenção")
    mes = ler_mes()
    resumo = indicadores.resumo_mensal(mes)
    linhas = [[setor, d["entregas"], d["avarias"], percentual(d["taxa_avaria"]),
               moeda(d["custo_reposicao"]), d["cat"]] for setor, d in resumo.items()]
    tabela(f"Indicadores de {mes}",
           ["Setor", "Entregas", "Avarias", "Taxa avaria", "Custo reposição", "CAT"], linhas)
    mensagem("Ações recomendadas:", "titulo")
    for acao in indicadores.acoes_recomendadas(mes):
        mensagem("- " + acao)


def tela_relatorio() -> None:
    titulo("Relatório comparativo mensal")
    mes = ler_mes("Mês atual (MM/AAAA)")
    anterior = ler_opcional("Mês de comparação (MM/AAAA)", validacao.validar_mes)
    arq_csv = relatorios.exportar_comparativo_csv(mes, anterior)
    arq_txt = relatorios.exportar_resumo_txt(mes, anterior)
    mensagem(f"CSV gerado: {arq_csv}", "ok")
    mensagem(f"TXT gerado: {arq_txt}", "ok")


# --- Telas: administração -------------------------------------------------
def tela_usuarios() -> None:
    titulo("Usuários")
    tabela("Usuários cadastrados", ["Login", "Perfil"],
           [[u["login"], u["perfil"]] for u in auth.listar_usuarios()])
    if not confirmar("Criar novo usuário?"):
        return
    login = ler("Login", validacao.validar_texto, "Login", 3, 30)
    perfil = ler(f"Perfil ({', '.join(config.PERFIS_VALIDOS)})",
                 validacao.validar_opcao, config.PERFIS_VALIDOS, "Perfil")
    senha = getpass.getpass("Senha: ")
    auth.criar_usuario(login, senha, perfil)
    mensagem("Usuário criado.", "ok")


def tela_backup() -> None:
    titulo("Backup")
    arquivo = backup.fazer_backup()
    mensagem(f"Backup criado: {arquivo}", "ok")
    mensagem(f"Backups guardados: {len(backup.listar_backups())} "
             f"(máximo {config.MAX_BACKUPS_MANTIDOS})")


def tela_dados_exemplo() -> None:
    if dados_exemplo.popular():
        mensagem("Dados de exemplo carregados.", "ok")
    else:
        mensagem("O banco já possui dados; nada foi alterado.", "aviso")


def tela_alterar_senha(login: str) -> None:
    atual = getpass.getpass("Senha atual: ")
    nova = getpass.getpass("Nova senha: ")
    auth.alterar_senha(login, atual, nova)
    mensagem("Senha alterada.", "ok")


# --- Login e menu ---------------------------------------------------------
def tela_login() -> tuple[str, str] | None:
    titulo("Líder Madeiras - Controle de EPIs")
    for _ in range(config.MAX_TENTATIVAS_LOGIN):
        login: str = input("Login: ").strip().lower()
        senha: str = getpass.getpass("Senha: ")
        perfil = auth.autenticar(login, senha)
        if perfil:
            if senha == config.SENHA_ADMIN_PADRAO:
                mensagem("Senha padrão em uso! Troque em 'Alterar minha senha'.", "aviso")
            return login, perfil
        mensagem("Login ou senha inválidos.", "erro")
    mensagem("Número máximo de tentativas excedido.", "erro")
    return None


def executar(acao: Callable[[], None]) -> None:
    """Roda uma tela tratando qualquer erro esperado sem derrubar o sistema."""
    try:
        acao()
    except OperacaoCancelada:
        mensagem("Operação cancelada.", "aviso")
    except (ErroNegocio, ValueError) as erro:
        mensagem(str(erro), "erro")
    except sqlite3.Error as erro:
        mensagem(f"Erro no banco de dados: {erro}", "erro")


def menu_principal(login: str, perfil: str) -> None:
    opcoes: list[tuple[str, str, Callable[[], None]]] = [
        ("alertas", "Ver alertas", tela_alertas),
        ("entregas_registrar", "Registrar entrega de EPI", tela_registrar_entrega),
        ("entregas_consultar", "Consultar entregas", tela_listar_entregas),
        ("epis_consultar", "Consultar EPIs / estoque", tela_listar_epis),
        ("epis_gerenciar", "Cadastrar EPI", tela_cadastrar_epi),
        ("epis_gerenciar", "Repor estoque", tela_repor_estoque),
        ("funcionarios_consultar", "Listar funcionários", tela_listar_funcionarios),
        ("funcionarios_gerenciar", "Cadastrar funcionário", tela_cadastrar_funcionario),
        ("treinamentos", "Registrar treinamento (NR)", tela_registrar_treinamento),
        ("treinamentos", "Consultar treinamentos", tela_listar_treinamentos),
        ("ocorrencias", "Registrar ocorrência / CAT", tela_registrar_ocorrencia),
        ("ocorrencias", "Histórico de ocorrências", tela_historico_ocorrencias),
        ("indicadores", "Indicadores de prevenção", tela_indicadores),
        ("relatorios", "Exportar relatório comparativo", tela_relatorio),
        ("integridade", "Verificar integridade das assinaturas", tela_verificar_integridade),
        ("administracao", "Usuários", tela_usuarios),
        ("administracao", "Backup manual", tela_backup),
        ("administracao", "Carregar dados de exemplo", tela_dados_exemplo),
        ("senha", "Alterar minha senha", lambda: tela_alterar_senha(login)),
    ]
    permitidas = [(r, f) for (p, r, f) in opcoes if auth.tem_permissao(perfil, p)]

    while True:
        titulo(f"Menu principal  |  usuário: {login} ({perfil})")
        criticos = sum(1 for a in alertas.todos_alertas() if a.nivel == config.NIVEL_CRITICO)
        if criticos:
            mensagem(f"{criticos} alerta(s) CRÍTICO(S) pendente(s)!", "aviso")
        for numero, (rotulo, _) in enumerate(permitidas, start=1):
            print(f"  {numero:>2} - {rotulo}")
        print("   0 - Sair")
        escolha: str = input("Escolha uma opção: ").strip()
        if escolha == "0":
            mensagem("Até logo!", "info")
            return
        try:
            indice: int = validacao.validar_inteiro(escolha, "Opção", 1, len(permitidas))
        except ValueError as erro:
            mensagem(str(erro), "erro")
            continue
        executar(permitidas[indice - 1][1])
        pausar()
