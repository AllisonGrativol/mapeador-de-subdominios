# Arquitetura — Mapeador de Subdomínios

## Visão geral

Mapeamento educacional de superfície de ataque e enumeração de subdomínios em alvos autorizados.

## Componentes planejados

- Entrada e validação: inventário de ativos próprios, resolução DNS, relatórios e escopo autorizado.
- Núcleo: regras isoladas da interface, para facilitar testes.
- Saída: resultados legíveis para pessoas e, quando fizer sentido, formato estruturado para automação.
- Observabilidade: logs sem segredos e mensagens acionáveis.

## Princípios

- Começar pelo menor fluxo completo.
- Não coletar nem enviar dados sem necessidade explícita.
- Falhar de forma segura e explicar o limite encontrado.
- Manter exemplos reproduzíveis e testes junto do código.
