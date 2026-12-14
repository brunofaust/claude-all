---
name: web-design-guidelines
description: >-
  Revise o código de UI quanto à conformidade com as Web Interface Guidelines. Use quando solicitado a "revisar minha UI", "verificar acessibilidade", "auditar o design", "revisar a UX" ou "verificar meu site em relação às práticas recomendadas".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise arquivos quanto à conformidade com as Web Interface Guidelines.

## Como funciona

1. Busque as diretrizes mais recentes no URL de origem abaixo
1. Leia os arquivos especificados (ou solicite ao usuário os arquivos/padrão)
1. Verifique em relação a todas as regras das diretrizes buscadas
1. Emita os achados no formato conciso `file:line`

## Fonte das diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo buscado contém todas as regras e as instruções de formato de saída.

## Uso

Quando um usuário fornece um argumento de arquivo ou padrão:

1. Busque as diretrizes no URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes buscadas
1. Emita os achados usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
