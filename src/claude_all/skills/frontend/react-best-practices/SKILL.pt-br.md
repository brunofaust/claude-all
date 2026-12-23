---
name: vercel-react-best-practices
description: "Diretrizes de performance React e Next.js da Vercel. Use ao escrever, revisar ou refatorar código React/Next.js para renderização, data fetching ou tamanho do bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Melhores Práticas React da Vercel

Guia abrangente de otimização de performance para aplicações React e Next.js, mantido pela Vercel. Contém 70 regras em 8 categorias, priorizadas por impacto para guiar refatoração automatizada e geração de código.

## Quando Aplicar

Referencie estas diretrizes quando:
- Escrevendo novos componentes React ou páginas Next.js
- Implementando data fetching (client ou server-side)
- Revisando código para problemas de performance
- Refatorando código React/Next.js existente
- Otimizando tamanho do bundle ou tempos de carregamento

## Categorias de Regras por Prioridade

| Prioridade | Categoria | Impacto | Prefixo |
|----------|----------|--------|--------|
| 1 | Eliminando Waterfalls | CRÍTICO | `async-` |
| 2 | Otimização de Tamanho do Bundle | CRÍTICO | `bundle-` |
| 3 | Performance Server-Side | ALTO | `server-` |
| 4 | Data Fetching Client-Side | MÉDIO-ALTO | `client-` |
| 5 | Otimização de Re-render | MÉDIO | `rerender-` |
| 6 | Performance de Renderização | MÉDIO | `rendering-` |
| 7 | Performance JavaScript | BAIXO-MÉDIO | `js-` |
| 8 | Padrões Avançados | BAIXO | `advanced-` |

## Referência Rápida

### 1. Eliminando Waterfalls (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condições sync baratas antes de await em flags ou valores remotos
- `async-defer-await` - Mova await para branches onde realmente usado
- `async-parallel` - Use Promise.all() para operações independentes
- `async-dependencies` - Use better-all para dependências parciais
- `async-api-routes` - Inicie promises cedo, await tarde em API routes
- `async-suspense-boundaries` - Use Suspense para stream de conteúdo

### 2. Otimização de Tamanho do Bundle (CRÍTICO)

- `bundle-barrel-imports` - Importe diretamente, evite barrel files
- `bundle-analyzable-paths` - Prefira paths de import e file-system estaticamente analisáveis para evitar bundles e traces amplos
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carregue analytics/logging após hidratação
- `bundle-conditional` - Carregue módulos só quando feature ativada
- `bundle-preload` - Preload no hover/focus para velocidade percebida

### 3. Performance Server-Side (ALTO)

- `server-auth-actions` - Autentique server actions como API routes
- `server-cache-react` - Use React.cache() para deduplicação por-request
- `server-cache-lru` - Use cache LRU para caching cross-request
- `server-dedup-props` - Evite serialização duplicada em props RSC
- `server-hoist-static-io` - Eleve I/O estático (fonts, logos) para nível de módulo
- `server-no-shared-module-state` - Evite estado mutável de request em nível de módulo em RSC/SSR
- `server-serialization` - Minimize dados passados a client components
- `server-parallel-fetching` - Reestruture componentes para paralelizar fetches
- `server-parallel-nested-fetching` - Encadeie fetches aninhados por item em Promise.all
- `server-after-nonblocking` - Use after() para operações non-blocking

### 4. Data Fetching Client-Side (MÉDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicação automática de requests
- `client-event-listeners` - Deduplique global event listeners
- `client-passive-event-listeners` - Use passive listeners para scroll
- `client-localstorage-schema` - Versione e minimize dados localStorage

### 5. Otimização de Re-render (MÉDIO)

- `rerender-defer-reads` - Não se inscreva em estado só usado em callbacks
- `rerender-memo` - Extraia trabalho caro em componentes memoizados
- `rerender-memo-with-default-value` - Eleve default props não-primitivas
- `rerender-dependencies` - Use dependências primitivas em effects
- `rerender-derived-state` - Inscreva-se em booleanos derivados, não valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante render, não effects
- `rerender-functional-setstate` - Use functional setState para callbacks estáveis
- `rerender-lazy-state-init` - Passe função para useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks com dependências independentes
- `rerender-move-effect-to-event` - Coloque lógica de interação em event handlers
- `rerender-transitions` - Use startTransition para updates não-urgentes
- `rerender-use-deferred-value` - Adie renders caros para manter input responsivo
- `rerender-use-ref-transient-values` - Use refs para valores transientes frequentes
- `rerender-no-inline-components` - Não defina componentes dentro de componentes

### 6. Performance de Renderização (MÉDIO)

- `rendering-animate-svg-wrapper` - Anime div wrapper, não elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas longas
- `rendering-hoist-jsx` - Extraia JSX estático fora de componentes
- `rendering-svg-precision` - Reduza precisão de coordenadas SVG
- `rendering-hydration-no-flicker` - Use inline script para dados client-only
- `rendering-hydration-suppress-warning` - Suprima mismatches esperados
- `rendering-activity` - Use componente Activity para show/hide
- `rendering-conditional-render` - Use ternário, não && para condicionais
- `rendering-usetransition-loading` - Prefira useTransition para estado de loading
- `rendering-resource-hints` - Use React DOM resource hints para preloading
- `rendering-script-defer-async` - Use defer ou async em script tags

### 7. Performance JavaScript (BAIXO-MÉDIO)

- `js-batch-dom-css` - Agrupe mudanças CSS via classes ou cssText
- `js-index-maps` - Construa Map para lookups repetidos
- `js-cache-property-access` - Cache propriedades de objeto em loops
- `js-cache-function-results` - Cache resultados de função em Map de nível de módulo
- `js-cache-storage` - Cache leituras localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiplos filter/map em um loop
- `js-length-check-first` - Verifique length do array antes de comparação cara
- `js-early-exit` - Retorne cedo de funções
- `js-hoist-regexp` - Eleve criação de RegExp fora de loops
- `js-min-max-loop` - Use loop para min/max em vez de sort
- `js-set-map-lookups` - Use Set/Map para lookups O(1)
- `js-tosorted-immutable` - Use toSorted() para imutabilidade
- `js-flatmap-filter` - Use flatMap para map e filter em uma passada
- `js-request-idle-callback` - Adie trabalho não-crítico para idle time do browser

### 8. Padrões Avançados (BAIXO)

- `advanced-effect-event-deps` - Não coloque resultados de `useEffectEvent` em deps de effect
- `advanced-event-handler-refs` - Armazene event handlers em refs
- `advanced-init-once` - Inicialize app uma vez por app load
- `advanced-use-latest` - useLatest para refs de callback estáveis

## Como Usar

Leia arquivos de regra individuais para explicações detalhadas e exemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada arquivo de regra contém:
- Breve explicação de por que importa
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Compilado Completo

Para o guia completo com todas as regras expandidas: `AGENTS.md`
