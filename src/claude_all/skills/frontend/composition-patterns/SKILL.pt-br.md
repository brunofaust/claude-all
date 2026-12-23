---
name: vercel-composition-patterns
description: "Padrões de composição React que escalam. Use ao refatorar proliferação de props booleanas ou ao projetar compound components, render props, context providers ou APIs reutilizáveis."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Padrões de Composição React

Padrões de composição para construir componentes React flexíveis e mantíveis. Evite proliferação de props booleanas usando compound components, lifting de estado e composição de internos. Esses padrões tornam bases de código mais fáceis para humanos e agentes de IA trabalharem conforme escalam.

## Quando Aplicar

Referencie estas diretrizes quando:

- Refatorando componentes com muitas props booleanas
- Construindo bibliotecas de componentes reutilizáveis
- Projetando APIs de componente flexíveis
- Revisando arquitetura de componentes
- Trabalhando com compound components ou context providers

## Categorias de Regras por Prioridade

| Prioridade | Categoria                | Impacto | Prefixo          |
| ---------- | ----------------------- | ------ | --------------- |
| 1          | Arquitetura de Componente  | HIGH   | `architecture-` |
| 2          | Gerenciamento de Estado        | MEDIUM | `state-`        |
| 3          | Padrões de Implementação | MEDIUM | `patterns-`     |
| 4          | APIs React 19           | MEDIUM | `react19-`      |

## Referência Rápida

### 1. Arquitetura de Componente (HIGH)

- `architecture-avoid-boolean-props` - Não adicione props booleanas para customizar comportamento; use composição
- `architecture-compound-components` - Estruture componentes complexos com contexto compartilhado

### 2. Gerenciamento de Estado (MEDIUM)

- `state-decouple-implementation` - Provider é o único lugar que sabe como o estado é gerenciado
- `state-context-interface` - Defina interface genérica com estado, actions, meta para injeção de dependência
- `state-lift-state` - Mova estado para componentes provider para acesso entre siblings

### 3. Padrões de Implementação (MEDIUM)

- `patterns-explicit-variants` - Crie componentes de variante explícitos em vez de modos booleanos
- `patterns-children-over-render-props` - Use children para composição em vez de renderX props

### 4. APIs React 19 (MEDIUM)

> **⚠️ Apenas React 19+.** Pule esta seção se usando React 18 ou anterior.

- `react19-no-forwardref` - Não use `forwardRef`; use `use()` em vez de `useContext()`

## Como Usar

Leia arquivos de regra individuais para explicações detalhadas e exemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada arquivo de regra contém:

- Breve explicação de por que importa
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Compilado Completo

Para o guia completo com todas as regras expandidas: `AGENTS.md`
