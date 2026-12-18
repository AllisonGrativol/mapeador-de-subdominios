# Mapeador de Subdomínios

![Mapeador de Subdomínios](assets/banner.svg)

<p align="center"><img src="assets/logo.svg" alt="Logotipo Mapeador de Subdomínios" width="120"></p>

Mapeamento educacional de superfície de ataque e enumeração de subdomínios em alvos autorizados.

> **Status:** MVP funcional testado em 2026-12-17 — CLI em Python (só biblioteca padrão), 12 testes automatizados passando, modo de simulação offline e trava de autorização antes de qualquer consulta DNS real.

## ⚠️ Uso ético e autorizado (leia antes)

Esta é uma ferramenta **educacional e defensiva** de cibersegurança, feita para você conhecer a superfície de ataque dos **seus próprios** domínios. Use **somente** em domínios seus ou com **autorização expressa e documentada** do responsável. Enumerar subdomínios de terceiros sem permissão pode violar termos de uso e a legislação aplicável — e não é o objetivo deste projeto.

A ferramenta reforça isso no código: consultas DNS reais só acontecem com a flag `--autorizado` (ou confirmação interativa digitando `AUTORIZADO`). Sem isso, ela recusa e explica o motivo. Para estudar e demonstrar sem tocar na rede, use `--simular`.

## O que ela faz

- Testa prefixos de subdomínio (wordlist embutida com 46 prefixos comuns, ou a sua com `--wordlist`) contra um domínio.
- Resolve cada candidato via DNS (`socket.gethostbyname`) e lista os que existem, com o IP.
- Saída em **texto**, **JSON** ou **CSV** (`--formato`), com opção de salvar em arquivo (`--saida`).
- Modo **`--simular` / `--offline`**: nenhuma consulta de rede; resolve a partir de um mapa fictício local (IPs de documentação 192.0.2.0/24), ideal para aprender e demonstrar.
- Validação de domínio e de wordlist, mensagens de erro claras em português.

## Instalação

Requer apenas **Python 3.10+** — nenhuma dependência externa, nada para instalar com pip.

```bash
git clone https://github.com/AllisonGrativol/mapeador-de-subdominios.git
cd mapeador-de-subdominios
python3 src/main.py --help
```

## Uso

### 1. Simulação offline (sem rede, para estudar)

```bash
python3 src/main.py exemplo.com --simular
```

Saída real:

```text
[SIMULAÇÃO — dados fictícios, nenhuma consulta DNS foi feita]
Domínio: exemplo.com
Prefixos testados: 46
Subdomínios encontrados: 5
  www.exemplo.com -> 192.0.2.10
  mail.exemplo.com -> 192.0.2.20
  api.exemplo.com -> 192.0.2.30
  app.exemplo.com -> 192.0.2.50
  blog.exemplo.com -> 192.0.2.40
```

### 2. Mapear um domínio seu (DNS real, com autorização)

```bash
python3 src/main.py seudominio.com.br --autorizado
```

Sem `--autorizado` (e fora de um terminal interativo), a ferramenta recusa:

```text
Recusado: consultas DNS reais exigem a flag --autorizado.
USO ÉTICO: esta ferramenta é educacional e defensiva. Use SOMENTE em domínios
seus ou com autorização expressa e documentada do responsável. Não enumere
subdomínios de terceiros sem permissão.
```

### 3. Wordlist própria e saída em JSON/CSV

```bash
# minha-wordlist.txt: um prefixo por linha, linhas com # são comentários
python3 src/main.py seudominio.com.br --autorizado --wordlist minha-wordlist.txt --formato json --saida resultado.json
python3 src/main.py seudominio.com.br --autorizado --formato csv
```

## Testes

12 testes com `unittest` (biblioteca padrão), **sem rede** — DNS é mockado e o modo simulado é exercitado de ponta a ponta, incluindo a recusa sem autorização:

```bash
python3 -m unittest discover -s tests -v
# Ran 12 tests ... OK
```

## Limites honestos

- Só encontra subdomínios que estejam na wordlist e resolvam via DNS público — não é uma enumeração completa (sem fontes passivas, sem brute-force massivo, sem IPv6/AAAA, sem registros CNAME/MX/TXT).
- Resolução sequencial, um nome por vez: wordlists enormes demoram.
- Um nome que resolve não significa que há um serviço ativo nele; e wildcard DNS pode gerar falsos positivos.
- O modo `--simular` usa dados fictícios fixos — serve para aprender o fluxo, não para mapear nada de verdade.
- A trava `--autorizado` é uma confirmação de responsabilidade, não uma verificação legal: quem usa responde pelo uso.

## Estrutura

```text
.
├── assets/banner.svg
├── docs/architecture.md
├── src/main.py          # CLI completa (biblioteca padrão)
├── tests/test_main.py   # 12 testes, sem rede
├── PROMPT-MUSE.md
├── .gitignore
├── LICENSE
└── README.md
```

## Roadmap

- [x] Definir o menor caso de uso funcional
- [x] Implementar o núcleo com testes
- [x] Adicionar exemplo reproduzível de uso (modo `--simular`)
- [x] Revisar segurança, privacidade e limites (trava de autorização)
- [ ] Consultas em paralelo com limite de ritmo
- [ ] Detecção de wildcard DNS

## PROMPT PARA COLOCAR NO MUSE

Copie o texto abaixo e cole no Muse para ele instalar, implementar, testar e deixar esta ferramenta funcionando no seu computador:

```text
Muse, instale e deixe funcionando neste computador a ferramenta Mapeador de Subdomínios.

Repositório: https://github.com/AllisonGrativol/mapeador-de-subdominios
O que ela é: Mapeamento educacional de superfície de ataque e enumeração de subdomínios em alvos autorizados.
Topics do projeto: python, cybersecurity, recon, dns, ethical-hacking, educacao

Faça tudo, nesta ordem, sem pular etapa:

1. ANALISE O REPOSITÓRIO INTEIRO antes de programar: README.md, docs/architecture.md, descrição, topics e estrutura de pastas. Entenda qual é a ferramenta, para quem ela serve e qual é o menor funcionamento real e útil dela. Se algo estiver ambíguo, escolha a opção mais simples e segura e me diga o que escolheu.

2. IMPLEMENTE O CÓDIGO COMPLETO E FUNCIONAL dentro de src/, certinho e organizado: ponto de entrada claro (ex.: src/main.py ou CLI equivalente), código limpo e comentado em português onde ajudar, mensagens de erro claras, sem senha/token/dado pessoal no código, e requirements.txt ou pyproject.toml quando houver dependências (prefira biblioteca padrão e ferramentas gratuitas). Nada de código de mentira, função vazia ou "TODO" no caminho principal.

3. CRIE TESTES em tests/ cobrindo o caminho principal e os erros mais comuns, e RODE os testes até todos passarem. Se um teste falhar, corrija o código, não o teste só para passar.

4. INSTALE A FERRAMENTA NESTE COMPUTADOR: baixe/clone o repositório, instale as dependências, configure o que for preciso e deixe um comando ou atalho pronto para eu usar. Peça minha confirmação antes de instalar algo fora da pasta do projeto ou que peça permissão de administrador, e não apague meus arquivos.

5. DOCUMENTE INSTALAÇÃO E USO passo a passo no README, em português brasileiro simples, com exemplos reais de comando (entrada e saída esperada), para qualquer pessoa saber utilizar a ferramenta certinho sem precisar adivinhar nada. Atualize o README somente com o que foi realmente implementado e testado — nunca apresente como pronto algo que não funciona.

6. ORGANIZE AS IMAGENS: mantenha o banner em assets/banner.svg referenciado no topo do README e, quando fizer sentido, adicione diagrama ou imagem de exemplo em assets/ explicando o fluxo da ferramenta. Deixe a estrutura profissional: README, PROMPT-MUSE.md, docs/architecture.md, LICENSE, .gitignore, src/, tests/ e assets/.

SEGURANÇA E ÉTICA: esta é uma ferramenta educacional/defensiva. Ela só pode ser usada em sistemas próprios, laboratório local ou alvos com autorização expressa e escopo documentado. Não implemente função para invadir, danificar, roubar dados ou burlar proteção de terceiros; inclua esse aviso no README e, quando fizer sentido, uma confirmação de autorização antes de executar.

7. VERIFIQUE EXECUTANDO DE VERDADE: rode a ferramenta com um exemplo real, mostre a saída, rode os testes de novo e só considere pronto quando funcionar. No final, me entregue um resumo curto: o que a ferramenta faz, onde ficou instalada, o comando para usar, o que foi testado e passou, e como desinstalar se eu quiser.

Meta: sair de repositório só organizado para ferramenta nota 10 — funcionando, testada, documentada e bonita.

AUTONOMIA TOTAL (prompt único): este é um super prompt de ponta a ponta — eu mando uma vez só e você faz tudo lá dentro, sem eu precisar mandar vários comandos depois. Não pare no meio, não faça perguntas desnecessárias e decida sozinho todos os detalhes razoáveis (estrutura, nomes de arquivos, biblioteca gratuita, formato de saída). Só pare e me pergunte se houver bloqueio real de permissão/segurança ou uma decisão que só eu posso tomar. Se uma etapa falhar, tente outra forma segura antes de desistir, e continue até a ferramenta estar funcionando e testada.
```

## Licença

MIT. Consulte `LICENSE`.
