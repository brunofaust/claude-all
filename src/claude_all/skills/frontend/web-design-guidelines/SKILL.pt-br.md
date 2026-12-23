---
name: web-design-guidelines
description: >-
  Revise código de UI para conformidade com Web Interface Guidelines. Use quando pedido para "revise minha UI", "verifique acessibilidade", "audite design", "revise UX" ou "verifique meu site contra best practices".
argument-hint: <arquivo-ou-padrão>
---

# Web Interface Guidelines

Revise arquivos para conformidade com Web Interface Guidelines.

## Como Funciona

1. Busque as diretrizes mais recentes da URL de origem abaixo
1. Leia os arquivos especificados (ou peça ao usuário arquivos/padrão)
1. Verifique contra todas as regras nas diretrizes buscadas
1. Saída de achados no formato terso `arquivo:linha`

## Fonte das Diretrizes

Busque diretrizes frescas antes de cada revisão:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar as regras mais recentes. O conteúdo buscado contém todas as regras e instruções de formato de saída.

## Uso

Quando um usuário fornece um argumento de arquivo ou padrão:

1. Busque diretrizes da URL de origem acima
1. Leia os arquivos especificados
1. Aplique todas as regras das diretrizes buscadas
1. Saída de achados usando o formato especificado nas diretrizes

Se nenhum arquivo especificado, pergunte ao usuário quais arquivos revisar.
