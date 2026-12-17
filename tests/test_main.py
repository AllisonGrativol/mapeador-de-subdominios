"""Testes do Mapeador de Subdomínios — sem rede (mocks e modo simulado)."""

import contextlib
import importlib.util
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CAMINHO = Path(__file__).resolve().parents[1] / "src" / "main.py"
spec = importlib.util.spec_from_file_location("mapeador_main", CAMINHO)
main_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main_mod)


class TestValidarDominio(unittest.TestCase):
    def test_dominio_valido_e_normalizacao(self):
        self.assertEqual(main_mod.validar_dominio("Exemplo.COM.br"),
                         "exemplo.com.br")
        self.assertEqual(
            main_mod.validar_dominio("https://exemplo.com/pagina"),
            "exemplo.com")

    def test_dominio_invalido(self):
        for ruim in ["", "sem-ponto", "-invalido.com", "exa mplo.com", "a..com"]:
            with self.assertRaises(ValueError):
                main_mod.validar_dominio(ruim)


class TestWordlist(unittest.TestCase):
    def test_carrega_ignora_comentarios_e_duplicados(self):
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "wl.txt"
            arquivo.write_text("# comentário\nwww\n\napi\nwww\n",
                               encoding="utf-8")
            self.assertEqual(main_mod.carregar_wordlist(arquivo),
                             ["www", "api"])

    def test_wordlist_vazia_ou_invalida(self):
        with tempfile.TemporaryDirectory() as tmp:
            vazio = Path(tmp) / "vazio.txt"
            vazio.write_text("# só comentário\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                main_mod.carregar_wordlist(vazio)
            ruim = Path(tmp) / "ruim.txt"
            ruim.write_text("prefixo inválido!\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                main_mod.carregar_wordlist(ruim)


class TestMapear(unittest.TestCase):
    def test_mapear_com_resolver_falso(self):
        existentes = {"www.exemplo.com": "192.0.2.1",
                      "api.exemplo.com": "192.0.2.2"}
        resultados = main_mod.mapear(
            "exemplo.com", ["www", "naoexiste", "api"],
            resolver=lambda host: existentes.get(host))
        self.assertEqual(resultados, [
            {"subdominio": "www.exemplo.com", "ip": "192.0.2.1"},
            {"subdominio": "api.exemplo.com", "ip": "192.0.2.2"},
        ])

    def test_resolver_real_com_mock_de_socket(self):
        with mock.patch.object(socket, "gethostbyname",
                               return_value="192.0.2.99") as falso:
            self.assertEqual(main_mod.resolver_real("www.exemplo.com"),
                             "192.0.2.99")
            falso.assert_called_once_with("www.exemplo.com")
        with mock.patch.object(socket, "gethostbyname",
                               side_effect=socket.gaierror):
            self.assertIsNone(main_mod.resolver_real("nada.exemplo.com"))


class TestFormatos(unittest.TestCase):
    RESULTADOS = [{"subdominio": "www.exemplo.com", "ip": "192.0.2.10"}]

    def test_json(self):
        dados = json.loads(main_mod.formatar(
            self.RESULTADOS, "exemplo.com", "json", 45, True))
        self.assertEqual(dados["total_encontrado"], 1)
        self.assertTrue(dados["simulado"])
        self.assertEqual(dados["resultados"][0]["ip"], "192.0.2.10")

    def test_csv_e_texto(self):
        csv_saida = main_mod.formatar(self.RESULTADOS, "exemplo.com",
                                      "csv", 45, False)
        self.assertIn("subdominio,ip", csv_saida)
        self.assertIn("www.exemplo.com,192.0.2.10", csv_saida)
        texto = main_mod.formatar([], "exemplo.com", "texto", 45, False)
        self.assertIn("nenhum subdomínio", texto)


class TestCliEticaESimulacao(unittest.TestCase):
    def rodar(self, argv):
        saida, erros = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), \
                contextlib.redirect_stderr(erros):
            codigo = main_mod.main(argv)
        return codigo, saida.getvalue(), erros.getvalue()

    def test_recusa_sem_autorizado_e_sem_terminal(self):
        # Sem --autorizado e sem terminal interativo: recusa, sem DNS.
        with mock.patch.object(sys.stdin, "isatty", return_value=False), \
                mock.patch.object(socket, "gethostbyname") as dns:
            codigo, _, erros = self.rodar(["exemplo.com"])
        self.assertEqual(codigo, 2)
        self.assertIn("--autorizado", erros)
        dns.assert_not_called()

    def test_simular_nao_usa_rede_e_mostra_resultados(self):
        with mock.patch.object(socket, "gethostbyname") as dns:
            codigo, saida, _ = self.rodar(
                ["exemplo.com", "--simular", "--formato", "json"])
        self.assertEqual(codigo, 0)
        dns.assert_not_called()
        dados = json.loads(saida)
        hosts = [r["subdominio"] for r in dados["resultados"]]
        self.assertIn("www.exemplo.com", hosts)
        self.assertIn("api.exemplo.com", hosts)

    def test_autorizado_usa_dns_mockado(self):
        def falso(host):
            if host == "www.meusite.com":
                return "192.0.2.7"
            raise socket.gaierror

        with tempfile.TemporaryDirectory() as tmp:
            wl = Path(tmp) / "wl.txt"
            wl.write_text("www\napi\n", encoding="utf-8")
            with mock.patch.object(socket, "gethostbyname",
                                   side_effect=falso):
                codigo, saida, _ = self.rodar(
                    ["meusite.com", "--autorizado", "--wordlist", str(wl)])
        self.assertEqual(codigo, 0)
        self.assertIn("www.meusite.com -> 192.0.2.7", saida)
        self.assertIn("Subdomínios encontrados: 1", saida)

    def test_dominio_invalido_retorna_erro(self):
        codigo, _, erros = self.rodar(["invalido", "--simular"])
        self.assertEqual(codigo, 2)
        self.assertIn("domínio inválido", erros)


if __name__ == "__main__":
    unittest.main()
