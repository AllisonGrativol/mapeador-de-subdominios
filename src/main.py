#!/usr/bin/env python3
"""Mapeador de Subdomínios — ferramenta educacional de cibersegurança.

Enumera possíveis subdomínios de um domínio a partir de uma wordlist e tenta
resolver cada nome via DNS (``socket.gethostbyname``), listando os que existem.

USO ÉTICO OBRIGATÓRIO: use somente em domínios seus ou com autorização
expressa e documentada do responsável. Enumerar subdomínios de terceiros sem
permissão pode violar termos de uso e a legislação aplicável. Por isso a
ferramenta exige a flag ``--autorizado`` (ou confirmação interativa) antes de
fazer qualquer consulta DNS real. O modo ``--simular`` não usa rede e serve
para estudar/demonstrar o funcionamento com dados fictícios.

Somente biblioteca padrão do Python 3. Nenhuma dependência externa.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import socket
import sys
from pathlib import Path

# Wordlist embutida: prefixos comuns em inventários de ativos próprios.
WORDLIST_PADRAO = [
    "www", "mail", "webmail", "api", "app", "blog", "dev", "staging",
    "teste", "admin", "portal", "loja", "shop", "cdn", "static", "assets",
    "ftp", "smtp", "pop", "imap", "ns1", "ns2", "dns", "vpn", "remote",
    "suporte", "help", "docs", "status", "monitor", "backup", "db",
    "mysql", "painel", "login", "auth", "conta", "mobile", "m", "beta",
    "homologacao", "intranet", "git", "ci", "jenkins", "grafana",
]

# Mapa fictício do modo --simular (sem rede). IPs da faixa de documentação
# 192.0.2.0/24 (TEST-NET-1, RFC 5737), que nunca são endereços reais.
MAPA_SIMULACAO = {
    "www": "192.0.2.10",
    "mail": "192.0.2.20",
    "api": "192.0.2.30",
    "blog": "192.0.2.40",
    "app": "192.0.2.50",
}

_ROTULO_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
_DOMINIO_RE = re.compile(
    r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$"
)

AVISO_ETICO = (
    "USO ÉTICO: esta ferramenta é educacional e defensiva. Use SOMENTE em "
    "domínios seus ou com autorização expressa e documentada do responsável. "
    "Não enumere subdomínios de terceiros sem permissão."
)


def validar_dominio(dominio: str) -> str:
    """Normaliza e valida um domínio. Levanta ValueError se for inválido."""
    d = dominio.strip().lower()
    # Aceita colar uma URL e extrai só o host.
    d = re.sub(r"^[a-z][a-z0-9+.-]*://", "", d)
    d = d.split("/")[0].split(":")[0].rstrip(".")
    if not _DOMINIO_RE.match(d):
        raise ValueError(
            f"domínio inválido: {dominio!r}. Exemplo válido: exemplo.com.br"
        )
    return d


def carregar_wordlist(caminho: str | Path) -> list[str]:
    """Lê uma wordlist (um prefixo por linha; '#' comenta; vazias ignoradas)."""
    palavras: list[str] = []
    vistas: set[str] = set()
    for linha in Path(caminho).read_text(encoding="utf-8").splitlines():
        palavra = linha.strip().lower()
        if not palavra or palavra.startswith("#"):
            continue
        if not _ROTULO_RE.match(palavra):
            raise ValueError(f"prefixo inválido na wordlist: {palavra!r}")
        if palavra not in vistas:
            vistas.add(palavra)
            palavras.append(palavra)
    if not palavras:
        raise ValueError("wordlist vazia: nenhum prefixo válido encontrado.")
    return palavras


def resolver_real(host: str) -> str | None:
    """Resolve um host via DNS. Retorna o IP ou None se não resolver."""
    try:
        return socket.gethostbyname(host)
    except (socket.gaierror, UnicodeError, OSError):
        return None


def resolver_simulado(host: str) -> str | None:
    """Resolve a partir do mapa fictício local (sem rede)."""
    prefixo = host.split(".")[0]
    return MAPA_SIMULACAO.get(prefixo)


def mapear(dominio: str, palavras: list[str], resolver=resolver_real) -> list[dict]:
    """Testa cada prefixo e retorna só os subdomínios que resolveram."""
    encontrados = []
    for palavra in palavras:
        host = f"{palavra}.{dominio}"
        ip = resolver(host)
        if ip:
            encontrados.append({"subdominio": host, "ip": ip})
    return encontrados


def formatar(resultados: list[dict], dominio: str, formato: str,
             total_testado: int, simulado: bool) -> str:
    """Formata os resultados em texto, JSON ou CSV."""
    if formato == "json":
        return json.dumps(
            {
                "dominio": dominio,
                "simulado": simulado,
                "total_testado": total_testado,
                "total_encontrado": len(resultados),
                "resultados": resultados,
            },
            ensure_ascii=False,
            indent=2,
        )
    if formato == "csv":
        saida = io.StringIO()
        escritor = csv.writer(saida)
        escritor.writerow(["subdominio", "ip"])
        for r in resultados:
            escritor.writerow([r["subdominio"], r["ip"]])
        return saida.getvalue().rstrip("\n")
    # texto
    linhas = []
    if simulado:
        linhas.append("[SIMULAÇÃO — dados fictícios, nenhuma consulta DNS foi feita]")
    linhas.append(f"Domínio: {dominio}")
    linhas.append(f"Prefixos testados: {total_testado}")
    linhas.append(f"Subdomínios encontrados: {len(resultados)}")
    for r in resultados:
        linhas.append(f"  {r['subdominio']} -> {r['ip']}")
    if not resultados:
        linhas.append("  (nenhum subdomínio da wordlist resolveu)")
    return "\n".join(linhas)


def confirmar_autorizacao() -> bool:
    """Confirmação interativa quando --autorizado não foi passada."""
    print(AVISO_ETICO, file=sys.stderr)
    try:
        resposta = input(
            "Você confirma que é dono deste domínio ou tem autorização "
            "expressa para mapeá-lo? Digite AUTORIZADO para continuar: "
        )
    except EOFError:
        return False
    return resposta.strip().upper() == "AUTORIZADO"


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mapeador-de-subdominios",
        description=(
            "Enumera subdomínios de um domínio autorizado usando uma "
            "wordlist e resolução DNS. Ferramenta educacional de "
            "cibersegurança defensiva."
        ),
        epilog=AVISO_ETICO + " Para estudar sem rede, use --simular.",
    )
    parser.add_argument("dominio", help="domínio a mapear (ex.: exemplo.com.br)")
    parser.add_argument(
        "--autorizado", action="store_true",
        help="confirma que você é dono do domínio ou tem autorização expressa "
             "(obrigatório para consultas DNS reais)",
    )
    parser.add_argument(
        "--wordlist", metavar="ARQUIVO",
        help="arquivo com um prefixo por linha (padrão: wordlist embutida)",
    )
    parser.add_argument(
        "--formato", choices=["texto", "json", "csv"], default="texto",
        help="formato da saída (padrão: texto)",
    )
    parser.add_argument(
        "--saida", metavar="ARQUIVO",
        help="salva o resultado neste arquivo em vez de só imprimir",
    )
    parser.add_argument(
        "--simular", "--offline", dest="simular", action="store_true",
        help="modo offline: não usa rede, resolve a partir de um mapa "
             "fictício local para demonstração/estudo",
    )
    parser.add_argument(
        "--timeout", type=float, default=3.0, metavar="SEGUNDOS",
        help="timeout de cada resolução DNS (padrão: 3)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = criar_parser().parse_args(argv)

    try:
        dominio = validar_dominio(args.dominio)
        palavras = (
            carregar_wordlist(args.wordlist) if args.wordlist
            else list(WORDLIST_PADRAO)
        )
    except (ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2

    if args.simular:
        resolver = resolver_simulado
    else:
        # Trava ética: sem autorização explícita, nenhuma consulta DNS.
        if not args.autorizado:
            if sys.stdin.isatty():
                if not confirmar_autorizacao():
                    print("Operação cancelada: autorização não confirmada.",
                          file=sys.stderr)
                    return 2
            else:
                print(
                    "Recusado: consultas DNS reais exigem a flag --autorizado.\n"
                    + AVISO_ETICO
                    + "\nSe você tem autorização, rode de novo com --autorizado. "
                      "Para apenas estudar/demonstrar sem rede, use --simular.",
                    file=sys.stderr,
                )
                return 2
        socket.setdefaulttimeout(args.timeout)
        resolver = resolver_real

    resultados = mapear(dominio, palavras, resolver)
    texto = formatar(resultados, dominio, args.formato, len(palavras),
                     args.simular)
    print(texto)
    if args.saida:
        Path(args.saida).write_text(texto + "\n", encoding="utf-8")
        print(f"Resultado salvo em {args.saida}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
