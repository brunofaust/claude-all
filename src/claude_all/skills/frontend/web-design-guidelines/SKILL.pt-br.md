---
name: web-design-guidelines
description: >-
  Revise o código de UI quanto à conformidade com as Web Interface Guidelines. Use quando solicitado "review my UI", "check accessibility", "audit design", "review UX" ou "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise arquivos quanto à conformidade com as Web Interface Guidelines.

## Como funciona

1. Busque as diretrizes mais recentes na URL de origem abaixo
1. Leia os arquivos especificados (ou peça ao usuário os arquivos/padrão)
1. Verifique contra todas as regras das diretrizes buscadas
1. Saída dos achados no formato conciso `file:line`

## Fonte das diretrizes

Busque diretrizes novas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo buscado contém todas as regras e as instruções de formato de saída.

## Uso

Quando um usuário fornece um argumento de arquivo ou padrão:

1. Busque as diretrizes na URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes buscadas
1. Saída dos achados usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
