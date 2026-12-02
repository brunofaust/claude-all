---
name: web-design-guidelines
description: >-
  Revise o código da interface web para conformidade com as Web Interface Guidelines. Use quando solicitado a "revisar minha UI", "verificar acessibilidade", "auditar design", "revisar UX" ou "verificar meu site contra as melhores práticas".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise arquivos para conformidade com as Web Interface Guidelines.

## Como Funciona

1. Busque as diretrizes mais recentes da URL de origem abaixo
1. Leia os arquivos especificados (ou solicite ao usuário arquivos/padrão)
1. Verifique contra todas as regras nas diretrizes obtidas
1. Saída de descobertas no formato conciso `file:line`

## Fonte de Diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as últimas regras. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornece um arquivo ou padrão como argumento:

1. Busque diretrizes da URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes obtidas
1. Saída de descobertas usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
