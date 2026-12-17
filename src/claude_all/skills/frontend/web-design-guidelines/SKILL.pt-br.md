---
name: web-design-guidelines
description: >-
  Revise o código de interface do usuário para conformidade com as Diretrizes de Interface da Web. Use quando solicitado a "review my UI", "check accessibility", "audit design", "review UX", ou "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface da Web

Revise arquivos para conformidade com as Diretrizes de Interface da Web.

## Como Funciona

1. Busque as diretrizes mais recentes da URL de origem abaixo
1. Leia os arquivos especificados (ou solicite ao usuário arquivos/padrão)
1. Verifique todas as regras nas diretrizes obtidas
1. Exiba descobertas no formato conciso `file:line`

## Fonte das Diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as últimas regras. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornece um argumento de arquivo ou padrão:

1. Busque diretrizes da URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes obtidas
1. Exiba descobertas usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
