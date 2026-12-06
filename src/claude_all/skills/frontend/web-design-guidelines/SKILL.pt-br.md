---
name: web-design-guidelines
description: "Revise o código de interface do usuário para conformidade com as Diretrizes de Interface da Web. Use quando solicitado a \"revisar minha interface\", \"verificar acessibilidade\", \"auditar design\", \"revisar UX\" ou \"verificar meu site contra boas práticas\"."
argument-hint: <file-or-pattern>
---

# Diretrizes de Interface da Web

Revise arquivos para conformidade com as Diretrizes de Interface da Web.

## Como Funciona

1. Busca as diretrizes mais recentes da URL da fonte abaixo
1. Lê os arquivos especificados (ou solicita ao usuário arquivos/padrão)
1. Verifica contra todas as regras nas diretrizes obtidas
1. Saída de descobertas no formato conciso `file:line`

## Fonte das Diretrizes

Busque diretrizes frescas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo obtido contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornece um argumento de arquivo ou padrão:

1. Busca diretrizes da URL da fonte acima
1. Lê os arquivos especificados
1. Aplica todas as regras das diretrizes obtidas
1. Saída de descobertas usando o formato especificado nas diretrizes

Se nenhum arquivo for especificado, pergunte ao usuário quais arquivos revisar.
