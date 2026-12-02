---
name: vercel-react-best-practices
description: "Diretrizes de desempenho do React e Next.js da Vercel. Use ao escrever, revisar ou refatorar código React/Next.js para renderização, busca de dados ou tamanho do pacote."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Melhores Práticas do React da Vercel

Guia abrangente de otimização de desempenho para aplicações React e Next.js, mantido pela Vercel. Contém 70 regras em 8 categorias, priorizadas por impacto para orientar refatoração automatizada e geração de código.

## Quando Aplicar

Consulte estas diretrizes quando:
- Escrever novos componentes React ou páginas Next.js
- Implementar busca de dados (client-side ou server-side)
- Revisar código em busca de problemas de desempenho
- Refatorar código React/Next.js existente
- Otimizar tamanho do pacote ou tempos de carregamento

## Categorias de Regras por Prioridade

| Prioridade | Categoria | Impacto | Prefixo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascatas | CRÍTICO | `async-` |
| 2 | Otimização de Tamanho do Pacote | CRÍTICO | `bundle-` |
| 3 | Desempenho do Lado do Servidor | ALTO | `server-` |
| 4 | Busca de Dados do Lado do Cliente | MÉDIO-ALTO | `client-` |
| 5 | Otimização de Re-render | MÉDIO | `rerender-` |
| 6 | Desempenho de Renderização | MÉDIO | `rendering-` |
| 7 | Desempenho de JavaScript | BAIXO-MÉDIO | `js-` |
| 8 | Padrões Avançados | BAIXO | `advanced-` |

## Referência Rápida

### 1. Eliminando Cascatas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condições síncronas baratas antes de aguardar flags ou valores remotos
- `async-defer-await` - Mova o await para branches onde é realmente usado
- `async-parallel` - Use Promise.all() para operações independentes
- `async-dependencies` - Use better-all para dependências parciais
- `async-api-routes` - Inicie promessas cedo, aguarde tarde em rotas de API
- `async-suspense-boundaries` - Use Suspense para transmitir conteúdo

### 2. Otimização de Tamanho do Pacote (CRÍTICO)

- `bundle-barrel-imports` - Importe diretamente, evite arquivos de barril
- `bundle-analyzable-paths` - Prefira caminhos de importação e sistema de arquivos estaticamente analisáveis para evitar pacotes amplos e traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carregue analytics/logging após a hidratação
- `bundle-conditional` - Carregue módulos apenas quando um recurso é ativado
- `bundle-preload` - Pré-carregue ao passar o mouse/focar para velocidade percebida

### 3. Desempenho do Lado do Servidor (ALTO)

- `server-auth-actions` - Autentique ações de servidor como rotas de API
- `server-cache-react` - Use React.cache() para deduplicação por requisição
- `server-cache-lru` - Use cache LRU para cache entre requisições
- `server-dedup-props` - Evite serialização duplicada em props do RSC
- `server-hoist-static-io` - Mova I/O estático (fontes, logos) para o nível do módulo
- `server-no-shared-module-state` - Evite estado mutável de solicitação em nível de módulo em RSC/SSR
- `server-serialization` - Minimize dados passados para componentes de cliente
- `server-parallel-fetching` - Reestruture componentes para paralelizar buscas
- `server-parallel-nested-fetching` - Encadeie buscas aninhadas por item em Promise.all
- `server-after-nonblocking` - Use after() para operações não bloqueantes

### 4. Busca de Dados do Lado do Cliente (MÉDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicação automática de requisições
- `client-event-listeners` - Remova duplicação de ouvintes de eventos globais
- `client-passive-event-listeners` - Use ouvintes passivos para rolagem
- `client-localstorage-schema` - Versione e minimize dados do localStorage

### 5. Otimização de Re-render (MÉDIO)

- `rerender-defer-reads` - Não assine a estado usado apenas em callbacks
- `rerender-memo` - Extraia trabalho caro em componentes memoizados
- `rerender-memo-with-default-value` - Eleve props não primitivos padrão
- `rerender-dependencies` - Use dependências primitivas em efeitos
- `rerender-derived-state` - Assine booleanos derivados, não valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante a renderização, não em efeitos
- `rerender-functional-setstate` - Use setState funcional para callbacks estáveis
- `rerender-lazy-state-init` - Passe uma função para useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks com dependências independentes
- `rerender-move-effect-to-event` - Coloque lógica de interação em manipuladores de evento
- `rerender-transitions` - Use startTransition para atualizações não urgentes
- `rerender-use-deferred-value` - Adie renderizações caras para manter a entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitórios frequentes
- `rerender-no-inline-components` - Não defina componentes dentro de componentes

### 6. Desempenho de Renderização (MÉDIO)

- `rendering-animate-svg-wrapper` - Anime um div wrapper, não o elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas longas
- `rendering-hoist-jsx` - Extraia JSX estático fora dos componentes
- `rendering-svg-precision` - Reduza a precisão das coordenadas SVG
- `rendering-hydration-no-flicker` - Use script inline para dados apenas do cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use Activity component para mostrar/ocultar
- `rendering-conditional-render` - Use ternário, não && para condicionais
- `rendering-usetransition-loading` - Prefira useTransition para estado de carregamento
- `rendering-resource-hints` - Use dicas de recurso do React DOM para pré-carregamento
- `rendering-script-defer-async` - Use defer ou async em tags de script

### 7. Desempenho de JavaScript (BAIXO-MÉDIO)

- `js-batch-dom-css` - Agrupe mudanças de CSS via classes ou cssText
- `js-index-maps` - Crie Map para buscas repetidas
- `js-cache-property-access` - Armazene em cache propriedades de objetos em loops
- `js-cache-function-results` - Armazene em cache resultados de funções em Map de nível de módulo
- `js-cache-storage` - Armazene em cache leituras do localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiplos filter/map em um único loop
- `js-length-check-first` - Verifique o comprimento do array antes de comparação cara
- `js-early-exit` - Retorne antecipadamente das funções
- `js-hoist-regexp` - Eleve a criação de RegExp fora de loops
- `js-min-max-loop` - Use loop para min/max em vez de sort
- `js-set-map-lookups` - Use Set/Map para buscas O(1)
- `js-tosorted-immutable` - Use toSorted() para imutabilidade
- `js-flatmap-filter` - Use flatMap para mapear e filtrar em uma passagem
- `js-request-idle-callback` - Adie trabalho não crítico para o tempo ocioso do navegador

### 8. Padrões Avançados (BAIXO)

- `advanced-effect-event-deps` - Não coloque resultados de `useEffectEvent` em dependências de efeito
- `advanced-event-handler-refs` - Armazene manipuladores de evento em refs
- `advanced-init-once` - Inicialize o aplicativo uma vez por carregamento do aplicativo
- `advanced-use-latest` - useLatest para refs de callback estáveis

## Como Usar

Leia os arquivos de regras individuais para explicações detalhadas e exemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada arquivo de regras contém:
- Breve explicação de por que isso importa
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Completo Compilado

Para o guia completo com todas as regras expandidas: `AGENTS.md`
