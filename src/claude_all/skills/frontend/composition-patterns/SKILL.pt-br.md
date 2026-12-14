---
name: vercel-composition-patterns
description: "Padrões de composição do React que escalam. Use ao refatorar dispersão de props booleanas ou ao projetar componentes compostos, render props, provedores de contexto ou APIs reutilizáveis."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Padrões de Composição do React

Padrões de composição para construção de componentes React flexíveis e fáceis de manter. Evite a proliferação de props booleanas usando componentes compostos, elevando estado e compondo internos. Esses padrões tornam bases de código mais fáceis tanto para humanos quanto para agentes de IA à medida que escalam.

## Quando Aplicar

Referencie estas diretrizes quando:

- Refatorando componentes com muitas props booleanas
- Construindo bibliotecas de componentes reutilizáveis
- Projetando APIs flexíveis de componentes
- Revisando arquitetura de componentes
- Trabalhando com componentes compostos ou provedores de contexto

## Categorias de Regras por Prioridade

| Prioridade | Categoria                | Impacto | Prefixo          |
| ---------- | ------------------------ | ------- | ---------------- |
| 1          | Arquitetura de Componentes | ALTA    | `architecture-` |
| 2          | Gerenciamento de Estado  | MÉDIO   | `state-`        |
| 3          | Padrões de Implementação | MÉDIO   | `patterns-`     |
| 4          | APIs do React 19         | MÉDIO   | `react19-`      |

## Referência Rápida

### 1. Arquitetura de Componentes (ALTA)

- `architecture-avoid-boolean-props` - Não adicione props booleanas para personalizar o comportamento; use composição
- `architecture-compound-components` - Estruture componentes complexos com contexto compartido

### 2. Gerenciamento de Estado (MÉDIO)

- `state-decouple-implementation` - O provedor é o único lugar que sabe como o estado é gerenciado
- `state-context-interface` - Defina uma interface genérica com estado, ações e meta para injeção de dependência
- `state-lift-state` - Mova o estado para componentes provedores para acesso entre irmãos

### 3. Padrões de Implementação (MÉDIO)

- `patterns-explicit-variants` - Crie componentes de variantes explícitas em vez de modos booleanos
- `patterns-children-over-render-props` - Use children para composição em vez de props renderX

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

- Explicação breve de por que é importante
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Completo Compilado

Para o guia completo com todas as regras expandidas: `AGENTS.md`
