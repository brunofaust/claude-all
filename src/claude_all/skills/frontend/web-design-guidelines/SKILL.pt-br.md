---
name: web-design-guidelines
description: >-
  Revise código de UI para conformidade com as Diretrizes de Interface da Web. Use quando solicitado a "revisar minha UI", "verificar acessibilidade", "auditar design", "revisar UX" ou "verificar meu site contra melhores práticas".
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface da Web

Revise arquivos para conformidade com as Diretrizes de Interface da Web.

## Como Funciona

1. Obtenha as diretrizes mais recentes da URL da fonte abaixo
1. Leia os arquivos especificados (ou peça ao usuário arquivos/padrão)
1. Verifique contra todas as regras nas diretrizes obtidas
1. Saída de achados no formato conciso `file:line`

## Fonte das Diretrizes

Obtenha diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as últimas regras. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornecer um arquivo ou argumento de padrão:

1. Obtenha diretrizes da URL da fonte acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes obtidas
1. Saída de achados usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
