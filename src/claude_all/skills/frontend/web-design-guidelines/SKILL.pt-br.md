---
name: web-design-guidelines
description: >-
  Revise o código de UI para conformidade com as Web Interface Guidelines. Use quando for solicitado a "revisar minha interface", "verificar acessibilidade", "auditar design", "revisar UX" ou "verificar meu site contra as melhores práticas".
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface Web

Revise arquivos para conformidade com as Diretrizes de Interface Web.

## Como Funciona

1. Busque as diretrizes mais recentes a partir da URL de origem abaixo
1. Leia os arquivos especificados (ou peça ao usuário arquivos/padrão)
1. Verifique contra todas as regras nas diretrizes obtidas
1. Saída de achados no formato conciso `file:line`

## Fonte das Diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as últimas regras. O conteúdo recuperado contém todas as regras e instruções de formato de saída.

## Uso

Quando o usuário fornecer um arquivo ou argumento de padrão:

1. Busque diretrizes a partir da URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes obtidas
1. Saída de achados usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
