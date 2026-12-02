---
name: vercel-composition-patterns
description: "Padrões de composição do React que escalam. Use ao refatorar a proliferação de props booleanos ou ao projetar componentes compostos, props de renderização, provedores de contexto ou APIs reutilizáveis."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Padrões de Composição do React

Padrões de composição para construção de componentes React flexíveis e fáceis de manter. Evite
a proliferação de props booleanos usando componentes compostos, elevando o estado e
compondo internos. Esses padrões tornam bases de código mais fáceis para humanos e agentes de IA
trabalharem à medida que escalam.

## Quando Aplicar

Consulte estas diretrizes quando:

- Refatorar componentes com muitos props booleanos
- Construir bibliotecas de componentes reutilizáveis
- Projetar APIs flexíveis de componentes
- Revisar a arquitetura de componentes
- Trabalhar com componentes compostos ou provedores de contexto

## Categorias de Regras por Prioridade

| Prioridade | Categoria                | Impacto  | Prefixo          |
| -------- | ----------------------- | -------- | --------------- |
| 1        | Arquitetura de Componentes | ALTA   | `architecture-` |
| 2        | Gerenciamento de Estado   | MÉDIA  | `state-`        |
| 3        | Padrões de Implementação  | MÉDIA  | `patterns-`     |
| 4        | APIs do React 19          | MÉDIA  | `react19-`      |

## Referência Rápida

### 1. Arquitetura de Componentes (ALTA)

- `architecture-avoid-boolean-props` - Não adicione props booleanos para personalizar
  o comportamento; use composição
- `architecture-compound-components` - Estruture componentes complexos com contexto
  compartido

### 2. Gerenciamento de Estado (MÉDIA)

- `state-decouple-implementation` - O provedor é o único lugar que sabe como o
  estado é gerenciado
- `state-context-interface` - Defina uma interface genérica com estado, ações e meta
  para injeção de dependências
- `state-lift-state` - Mova o estado para componentes provedores para acesso de irmãos

### 3. Padrões de Implementação (MÉDIA)

- `patterns-explicit-variants` - Crie componentes de variante explícitos em vez de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composição em vez de
  props de renderização

### 4. APIs do React 19 (MÉDIA)

> **⚠️ Somente React 19+.** Pule esta seção se usar o React 18 ou anterior.

- `react19-no-forwardref` - Não use `forwardRef`; use `use()` em vez de `useContext()`

## Como Usar

Leia os arquivos de regras individuais para explicações detalhadas e exemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada arquivo de regras contém:

- Breve explicação de por que isso importa
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Completo Compilado

Para o guia completo com todas as regras expandidas: `AGENTS.md`
