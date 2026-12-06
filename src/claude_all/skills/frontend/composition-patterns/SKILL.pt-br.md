---
name: vercel-composition-patterns
description: "Padrões de composição React que escalam. Use ao refatorar proliferação de props booleanos ou ao projetar componentes compostos, render props, provedores de contexto ou APIs reutilizáveis."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Padrões de Composição React

Padrões de composição para construção de componentes React flexíveis e fáceis de manter. Evite
a proliferação de props booleanos usando componentes compostos, elevando estado e
compondo internos. Esses padrões tornam bases de código mais fáceis de trabalhar tanto para
humanos quanto para agentes de IA à medida que escalam.

## Quando Aplicar

Consulte estas diretrizes quando:

- Refatorar componentes com muitos props booleanos
- Construir bibliotecas de componentes reutilizáveis
- Projetar APIs de componentes flexíveis
- Revisar arquitetura de componentes
- Trabalhar com componentes compostos ou provedores de contexto

## Categorias de Regras por Prioridade

| Prioridade | Categoria                | Impacto | Prefixo          |
| ---------- | ------------------------ | ------- | ---------------- |
| 1          | Arquitetura de Componente | ALTA    | `architecture-` |
| 2          | Gerenciamento de Estado   | MÉDIO   | `state-`        |
| 3          | Padrões de Implementação  | MÉDIO   | `patterns-`     |
| 4          | APIs do React 19          | MÉDIO   | `react19-`      |

## Referência Rápida

### 1. Arquitetura de Componente (ALTA)

- `architecture-avoid-boolean-props` - Não adicione props booleanos para personalizar
  comportamento; use composição
- `architecture-compound-components` - Estruture componentes complexos com contexto
  compartilhado

### 2. Gerenciamento de Estado (MÉDIO)

- `state-decouple-implementation` - O Provider é o único lugar que sabe como o
  estado é gerenciado
- `state-context-interface` - Defina interface genérica com estado, ações e meta
  para injeção de dependência
- `state-lift-state` - Mova o estado para componentes de provider para acesso de
  irmãos

### 3. Padrões de Implementação (MÉDIO)

- `patterns-explicit-variants` - Crie componentes variantes explícitos em vez de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composição em vez de
  props renderX

### 4. APIs do React 19 (MÉDIO)

> **⚠️ Apenas React 19+.** Pule esta seção se estiver usando React 18 ou anterior.

- `react19-no-forwardref` - Não use `forwardRef`; use `use()` em vez de `useContext()`

## Como Usar

Leia arquivos de regras individuais para explicações detalhadas e exemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada arquivo de regra contém:

- Breve explicação de por que isso importa
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Compilado Completo

Para o guia completo com todas as regras expandidas: `AGENTS.md`
