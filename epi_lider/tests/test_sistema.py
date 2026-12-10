"""Testes automatizados. Execute: python -m unittest discover -s tests -v"""
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from src import (alertas, assinatura, auth, backup, database, estoque,  # noqa: E402
                 funcionarios, indicadores, ocorrencias, relatorios, validacao)
from src.erros import ErroNegocio  # noqa: E402


class BaseTeste(unittest.TestCase):
    """Cada teste usa um banco temporário isolado."""

    def setUp(self) -> None:
        self.pasta = tempfile.TemporaryDirectory()
        raiz = Path(self.pasta.name)
        for nome, valor in (("CAMINHO_BANCO", raiz / "epi.db"),
                            ("PASTA_BACKUP", raiz / "backups"),
                            ("PASTA_RELATORIOS", raiz / "relatorios")):
            patcher = patch.object(config, nome, valor)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.pasta.cleanup)
        database.inicializar_banco()
        hoje = date.today()
        self.epi = estoque.cadastrar_epi("Luva", "123", (hoje + timedelta(days=200)).isoformat(), 10, 20)
        self.func = funcionarios.cadastrar_funcionario("Ana", "Serraria", "A1")


class TestValidacao(unittest.TestCase):
    def test_inteiro_invalido(self):
        with self.assertRaises(ValueError):
            validacao.validar_inteiro("abc", "Qtd")

    def test_data_br_e_iso(self):
        self.assertEqual(validacao.validar_data("31/12/2026"), "2026-12-31")
        self.assertEqual(validacao.validar_data("2026-12-31"), "2026-12-31")
        with self.assertRaises(ValueError):
            validacao.validar_data("32/13/2026")

    def test_decimal_com_virgula(self):
        self.assertEqual(validacao.validar_decimal("12,5", "Custo"), 12.5)

    def test_mes_anterior(self):
        self.assertEqual(validacao.mes_anterior("2026-01"), "2025-12")


class TestAssinatura(BaseTeste):
    def test_entrega_baixa_estoque_e_gera_hash(self):
        entrega = assinatura.registrar_entrega(self.func, self.epi, 3)
        self.assertEqual(len(entrega.hash_assinatura), 64)
        self.assertEqual(estoque.buscar_epi(self.epi).quantidade, 7)
        self.assertEqual(assinatura.verificar_cadeia(), [])

    def test_estoque_insuficiente_nao_altera_nada(self):
        with self.assertRaises(ErroNegocio):
            assinatura.registrar_entrega(self.func, self.epi, 15)
        self.assertEqual(estoque.buscar_epi(self.epi).quantidade, 10)
        self.assertEqual(assinatura.listar_entregas(), [])

    def test_ca_vencido_bloqueia_entrega(self):
        vencido = estoque.cadastrar_epi("Óculos", "999", "2020-01-01", 5, 10)
        with self.assertRaises(ErroNegocio):
            assinatura.registrar_entrega(self.func, vencido, 1)

    def test_quantidade_invalida(self):
        with self.assertRaises(ValueError):
            assinatura.registrar_entrega(self.func, self.epi, "dois")

    def test_detecta_alteracao(self):
        assinatura.registrar_entrega(self.func, self.epi, 1)
        with database.transacao() as con:
            con.execute("UPDATE entregas SET quantidade = 9 WHERE id = 1")
        self.assertEqual(assinatura.verificar_cadeia(), [1])

    def test_detecta_remocao(self):
        for _ in range(3):
            assinatura.registrar_entrega(self.func, self.epi, 1)
        with database.transacao() as con:
            con.execute("DELETE FROM entregas WHERE id = 2")
        self.assertEqual(assinatura.verificar_cadeia(), [3])


class TestAuth(BaseTeste):
    def test_senha_nao_fica_em_texto_puro(self):
        auth.criar_usuario("maria", "segredo1", config.PERFIL_SST)
        linha = database.consultar("SELECT * FROM usuarios WHERE login = 'maria'")[0]
        self.assertNotIn("segredo1", linha["senha_hash"])
        self.assertEqual(auth.autenticar("maria", "segredo1"), config.PERFIL_SST)
        self.assertIsNone(auth.autenticar("maria", "errada"))

    def test_login_duplicado_e_senha_curta(self):
        auth.criar_usuario("joao", "segredo1", config.PERFIL_ADMIN)
        with self.assertRaises(ErroNegocio):
            auth.criar_usuario("joao", "outra123", config.PERFIL_ADMIN)
        with self.assertRaises(ValueError):
            auth.criar_usuario("novo", "123", config.PERFIL_ADMIN)

    def test_permissoes(self):
        self.assertTrue(auth.tem_permissao(config.PERFIL_ALMOXARIFE, "entregas_registrar"))
        self.assertFalse(auth.tem_permissao(config.PERFIL_ALMOXARIFE, "administracao"))


class TestAlertas(BaseTeste):
    def test_alertas_cruzados(self):
        hoje = date.today()
        estoque.cadastrar_epi("Botina", "555", (hoje + timedelta(days=5)).isoformat(), 3, 100)
        funcionarios.cadastrar_funcionario("Pedro", "Manutenção", "M1")
        categorias = {(a.nivel, a.categoria) for a in alertas.todos_alertas()}
        self.assertIn((config.NIVEL_ATENCAO, "Estoque"), categorias)
        self.assertIn((config.NIVEL_ATENCAO, "CA"), categorias)
        self.assertIn((config.NIVEL_CRITICO, "Compra"), categorias)
        self.assertIn((config.NIVEL_CRITICO, "NR"), categorias)  # NR obrigatória ausente

    def test_nr_vencida(self):
        funcionarios.registrar_treinamento(self.func, "NR-12", "2020-01-01")
        mensagens = [a.mensagem for a in alertas.alertas_reciclagem_nr()]
        self.assertTrue(any("NR-12 VENCIDA" in m for m in mensagens))


class TestIndicadoresERelatorio(BaseTeste):
    def test_taxa_custo_e_exportacao(self):
        mes = date.today().strftime("%Y-%m")
        assinatura.registrar_entrega(self.func, self.epi, 4)
        ocorrencias.registrar_ocorrencia("avaria", "Rasgou", self.func, epi_id=self.epi)
        self.assertEqual(indicadores.taxa_avaria_por_setor(mes)["Serraria"], 0.25)
        self.assertEqual(indicadores.custo_reposicao_por_setor(mes)["Serraria"], 20.0)
        self.assertTrue(any("Serraria" in a for a in indicadores.acoes_recomendadas(mes)))
        arq_csv = relatorios.exportar_comparativo_csv(mes)
        arq_txt = relatorios.exportar_resumo_txt(mes)
        self.assertTrue(arq_csv.exists() and arq_txt.exists())
        self.assertIn("Serraria", arq_csv.read_text(encoding="utf-8-sig"))

    def test_ocorrencia_exige_setor_ou_funcionario(self):
        with self.assertRaises(ErroNegocio):
            ocorrencias.registrar_ocorrencia("acidente", "Queda sem lesão")


class TestBackup(BaseTeste):
    def test_backup_e_restauracao(self):
        arquivo = backup.fazer_backup()
        self.assertTrue(arquivo.exists())
        estoque.cadastrar_epi("Novo", "777", "2030-01-01", 1, 1)
        backup.restaurar_backup(arquivo)
        self.assertEqual(len(estoque.listar_epis()), 1)

    def test_rotacao(self):
        config.PASTA_BACKUP.mkdir(parents=True, exist_ok=True)
        for i in range(config.MAX_BACKUPS_MANTIDOS + 3):
            (config.PASTA_BACKUP / f"epi_20200101_0000{i:02d}.db").write_text("x")
        backup.fazer_backup()
        self.assertEqual(len(backup.listar_backups()), config.MAX_BACKUPS_MANTIDOS)


if __name__ == "__main__":
    unittest.main()
