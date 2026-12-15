---
name: vercel-react-best-practices
description: "Diretrizes de desempenho em React e Next.js da Vercel. Use ao escrever, revisar ou refatorar código React/Next.js quanto a renderização, busca de dados ou tamanho do bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Boas práticas do React da Vercel

Guia completo de otimização de desempenho para aplicações React e Next.js, mantido pela Vercel. Contém 70 regras em 8 categorias, priorizadas por impacto para orientar refatoração automatizada e geração de código.

## Quando aplicar

Consulte estas diretrizes quando:

- Escrever novos componentes React ou páginas Next.js
- Implementar busca de dados (no cliente ou no servidor)
- Revisar código em busca de problemas de desempenho
- Refatorar código React/Next.js existente
- Otimizar tamanho do bundle ou tempos de carregamento

## Categorias de regras por prioridade

| Prioridade | Categoria | Impacto | Prefixo |
|----------|----------|--------|--------|
| 1 | Eliminação de waterfalls | CRITICAL | `async-` |
| 2 | Otimização do tamanho do bundle | CRITICAL | `bundle-` |
| 3 | Desempenho no servidor | HIGH | `server-` |
| 4 | Busca de dados no cliente | MEDIUM-HIGH | `client-` |
| 5 | Otimização de re-renderização | MEDIUM | `rerender-` |
| 6 | Desempenho de renderização | MEDIUM | `rendering-` |
| 7 | Desempenho em JavaScript | LOW-MEDIUM | `js-` |
| 8 | Padrões avançados | LOW | `advanced-` |

## Referência rápida

### 1. Eliminação de waterfalls (CRITICAL)

- `async-cheap-condition-before-await` - Verifique condições síncronas baratas antes de aguardar flags ou valores remotos
- `async-defer-await` - Mova o await para branches onde ele é realmente usado
- `async-parallel` - Use Promise.all() para operações independentes
- `async-dependencies` - Use better-all para dependências parciais
- `async-api-routes` - Inicie promises cedo, aguarde tarde em rotas de API
- `async-suspense-boundaries` - Use Suspense para transmitir conteúdo

### 2. Otimização do tamanho do bundle (CRITICAL)

- `bundle-barrel-imports` - Importe diretamente, evite barrel files
- `bundle-analyzable-paths` - Prefira caminhos de import e do sistema de arquivos analisáveis estaticamente para evitar bundles e traces amplos
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carregue analytics/logging após a hidratação
- `bundle-conditional` - Carregue módulos somente quando o recurso é ativado
- `bundle-preload` - Pré-carregue no hover/focus para velocidade percebida

### 3. Desempenho no servidor (HIGH)

- `server-auth-actions` - Autentique server actions como rotas de API
- `server-cache-react` - Use React.cache() para deduplicação por requisição
- `server-cache-lru` - Use cache LRU para cache entre requisições
- `server-dedup-props` - Evite serialização duplicada em props de RSC
- `server-hoist-static-io` - Eleve I/O estático (fontes, logos) para o nível do módulo
- `server-no-shared-module-state` - Evite estado mutável no nível do módulo compartilhado entre requisições em RSC/SSR
- `server-serialization` - Minimize dados passados a componentes do cliente
- `server-parallel-fetching` - Reestruture componentes para paralelizar buscas
- `server-parallel-nested-fetching` - Encadeie buscas aninhadas por item em Promise.all
- `server-after-nonblocking` - Use after() para operações não bloqueantes

### 4. Busca de dados no cliente (MEDIUM-HIGH)

- `client-swr-dedup` - Use SWR para deduplicação automática de requisições
- `client-event-listeners` - Deduplique listeners globais de eventos
- `client-passive-event-listeners` - Use listeners passivos para rolagem
- `client-localstorage-schema` - Versione e minimize dados em localStorage

### 5. Otimização de re-renderização (MEDIUM)

- `rerender-defer-reads` - Não se inscreva em estado usado somente em callbacks
- `rerender-memo` - Extraia trabalho caro para componentes memoizados
- `rerender-memo-with-default-value` - Eleve props padrão não primitivas
- `rerender-dependencies` - Use dependências primitivas em effects
- `rerender-derived-state` - Inscreva-se em booleanos derivados, não em valores brutos
- `rerender-derived-state-no-effect` - Derive o estado durante a renderização, não em effects
- `rerender-functional-setstate` - Use setState funcional para callbacks estáveis
- `rerender-lazy-state-init` - Passe uma função para useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks com dependências independentes
- `rerender-move-effect-to-event` - Coloque lógica de interação em event handlers
- `rerender-transitions` - Use startTransition para atualizações não urgentes
- `rerender-use-deferred-value` - Adie renderizações caras para manter a entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitórios frequentes
- `rerender-no-inline-components` - Não defina componentes dentro de componentes

### 6. Desempenho de renderização (MEDIUM)

- `rendering-animate-svg-wrapper` - Anime o wrapper div, não o elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas longas
- `rendering-hoist-jsx` - Extraia JSX estático para fora dos componentes
- `rendering-svg-precision` - Reduza a precisão das coordenadas SVG
- `rendering-hydration-no-flicker` - Use script inline para dados somente do cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use o componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternário, não && para condicionais
- `rendering-usetransition-loading` - Prefira useTransition para estado de carregamento
- `rendering-resource-hints` - Use resource hints do React DOM para preload
- `rendering-script-defer-async` - Use defer ou async em tags de script

### 7. Desempenho em JavaScript (LOW-MEDIUM)

- `js-batch-dom-css` - Agrupe mudanças de CSS via classes ou cssText
- `js-index-maps` - Construa um Map para buscas repetidas
- `js-cache-property-access` - Faça cache do acesso a propriedades em loops
- `js-cache-function-results` - Faça cache dos resultados de funções em um Map no nível do módulo
- `js-cache-storage` - Faça cache de leituras de localStorage/sessionStorage
- `js-combine-iterations` - Combine vários filter/map em um único loop
- `js-length-check-first` - Verifique o comprimento do array antes de uma comparação cara
- `js-early-exit` - Retorne cedo das funções
- `js-hoist-regexp` - Eleve a criação de RegExp para fora de loops
- `js-min-max-loop` - Use loop para min/max em vez de sort
- `js-set-map-lookups` - Use Set/Map para buscas O(1)
- `js-tosorted-immutable` - Use toSorted() para imutabilidade
- `js-flatmap-filter` - Use flatMap para mapear e filtrar em uma única passada
- `js-request-idle-callback` - Adie trabalho não crítico para o tempo ocioso do navegador

### 8. Padrões avançados (LOW)

- `advanced-effect-event-deps` - Não coloque resultados de `useEffectEvent` nas deps do effect
- `advanced-event-handler-refs` - Armazene event handlers em refs
- `advanced-init-once` - Inicialize o app uma vez por carregamento do app
- `advanced-use-latest` - useLatest para refs estáveis de callback

## Como usar

Leia arquivos de regra individuais para explicações detalhadas e exemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada arquivo de regra contém:
- Breve explicação do motivo de sua importância
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento compilado completo

Para o guia completo com todas as regras expandidas: `AGENTS.md`
