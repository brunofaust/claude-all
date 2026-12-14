---
name: vercel-composition-patterns
description: "Padrões de composição em React que escalam. Use ao refatorar a proliferação de props booleanas ou ao projetar componentes compostos, render props, provedores de contexto ou APIs reutilizáveis."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Padrões de Composição em React

Padrões de composição para construir componentes React flexíveis e fáceis de manter. Evite a
proliferação de props booleanas usando componentes compostos, elevando o estado e
compondo os internos. Esses padrões facilitam o trabalho de humanos e
agentes de IA em bases de código à medida que elas crescem.

## Quando aplicar

Consulte estas diretrizes quando:

- Refatorar componentes com muitas props booleanas
- Construir bibliotecas de componentes reutilizáveis
- Projetar APIs de componentes flexíveis
- Revisar a arquitetura de componentes
- Trabalhar com componentes compostos ou provedores de contexto

## Categorias de regras por prioridade

| Prioridade | Categoria                 | Impacto  | Prefixo         |
| ---------- | ------------------------- | -------- | --------------- |
| 1          | Arquitetura de componentes | HIGH     | `architecture-` |
| 2          | Gerenciamento de estado    | MEDIUM   | `state-`        |
| 3          | Padrões de implementação  | MEDIUM   | `patterns-`     |
| 4          | APIs do React 19           | MEDIUM   | `react19-`      |

## Referência rápida

### 1. Arquitetura de componentes (HIGH)

- `architecture-avoid-boolean-props` - Não adicione props booleanas para personalizar
  o comportamento; use composição
- `architecture-compound-components` - Estruture componentes complexos com
  contexto compartilhado

### 2. Gerenciamento de estado (MEDIUM)

- `state-decouple-implementation` - O provedor é o único lugar que sabe como
  o estado é gerenciado
- `state-context-interface` - Defina uma interface genérica com estado, ações, metadados
  para injeção de dependência
- `state-lift-state` - Mova o estado para componentes provedores para acesso entre irmãos

### 3. Padrões de implementação (MEDIUM)

- `patterns-explicit-variants` - Crie componentes de variante explícitos em vez de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composição em vez
  de props renderX

### 4. APIs do React 19 (MEDIUM)

> **⚠️ Somente React 19+.** Pule esta seção se estiver usando React 18 ou anterior.

- `react19-no-forwardref` - Não use `forwardRef`; use `use()` em vez de `useContext()`

## Como usar

Leia os arquivos de regras individuais para explicações detalhadas e exemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada arquivo de regra contém:

- Breve explicação do motivo de sua importância
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento completo compilado

Para o guia completo com todas as regras expandidas: `AGENTS.md`
