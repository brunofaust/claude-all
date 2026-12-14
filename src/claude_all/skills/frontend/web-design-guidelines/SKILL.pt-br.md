---
name: web-design-guidelines
description: >-
  Revise código de interface do usuário para conformidade com as Diretrizes de Interface da Web. Use quando solicitado a "revisar minha UI", "verificar acessibilidade", "auditar design", "revisar UX" ou "verificar meu site contra boas práticas".
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface da Web

Revise arquivos para conformidade com as Diretrizes de Interface da Web.

## Como Funciona

1. Busque as diretrizes mais recentes da URL abaixo
1. Leia os arquivos especificados (ou solicite ao usuário arquivos/padrão)
1. Verifique contra todas as regras nas diretrizes obtidas
1. Saída de descobertas no formato conciso `arquivo:linha`

## Fonte das Diretrizes

Busque diretrizes atualizadas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando o usuário fornece um arquivo ou argumento de padrão:

1. Busque as diretrizes da URL acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes obtidas
1. Saída de descobertas usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
