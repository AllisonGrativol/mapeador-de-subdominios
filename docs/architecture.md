# Arquitetura — Mapeador de Subdomínios

## Visão geral

Mapeamento educacional de superfície de ataque e enumeração de subdomínios em
alvos autorizados. MVP funcional em um único arquivo `src/main.py`, somente
biblioteca padrão do Python 3 (testado em 2026-12-17).

## Componentes

- **Entrada e validação**: `argparse` em português; `validar_dominio()`
  normaliza (aceita colar URL) e valida o domínio por regex;
  `carregar_wordlist()` lê prefixos de arquivo ignorando comentários (`#`),
  linhas vazias e duplicados, rejeitando prefixos inválidos.
- **Trava ética**: sem `--simular`, nenhuma consulta DNS acontece antes de
  `--autorizado` ou da confirmação interativa digitando `AUTORIZADO`. Sem
  terminal e sem a flag, a ferramenta recusa com código de saída 2.
- **Núcleo**: `mapear(dominio, palavras, resolver)` recebe a função de
  resolução injetada — `resolver_real` (`socket.gethostbyname`, com timeout)
  ou `resolver_simulado` (mapa fictício local, IPs 192.0.2.0/24, sem rede).
  A injeção permite testar tudo com mocks, sem rede.
- **Saída**: `formatar()` gera texto legível, JSON estruturado ou CSV;
  `--saida` grava em arquivo.
- **Wordlist embutida**: 46 prefixos comuns; substituível com `--wordlist`.

## Fluxo

```text
domínio + wordlist -> validação -> autorização? -> resolução DNS/simulação
                   -> só os que resolvem -> texto/JSON/CSV (+ arquivo opcional)
```

## Limites

Resolução sequencial, apenas registros A via resolvedor do sistema, sem
detecção de wildcard DNS e sem fontes passivas. Ver "Limites honestos" no
README.

## Princípios

- Menor fluxo completo, testável sem rede.
- Falhar de forma segura: na dúvida sobre autorização, não consultar.
- Nenhum dado coletado além do resultado pedido; nada é enviado a terceiros.
