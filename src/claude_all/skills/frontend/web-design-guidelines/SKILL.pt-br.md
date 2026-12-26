---
name: web-design-guidelines
description: >-
  Revise o código de interface do usuário para conformidade com as Web Interface Guidelines. Use quando solicitado a "revisar minha UI", "verificar acessibilidade", "auditar design", "revisar UX" ou "verificar meu site com as melhores práticas".
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface Web

Revise arquivos para conformidade com as Diretrizes de Interface Web.

## Como Funciona

1. Busque as diretrizes mais recentes da URL abaixo
2. Leia os arquivos especificados (ou peça arquivos/padrão ao usuário)
3. Verifique contra todas as regras nas diretrizes obtidas
4. Saída de descobertas no formato conciso `file:line`

## Fonte das Diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornece um arquivo ou argumento de padrão:

1. Busque diretrizes da fonte URL acima
2. Leia os arquivos especificados
3. Aplique todas as regras das diretrizes obtidas
4. Saída de descobertas usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
