---
name: vercel-react-best-practices
description: "Diretrizes de desempenho do React e Next.js da Vercel. Use ao escrever, revisar ou refatorar código React/Next.js para renderização, busca de dados ou tamanho do bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Melhores Práticas do React da Vercel

Guia completo de otimização de desempenho para aplicativos React e Next.js, mantido pela Vercel. Contém 70 regras em 8 categorias, priorizadas por impacto para guiar refatoração automatizada e geração de código.

## Quando Aplicar

Referencie estas diretrizes quando:
- Escrevendo novos componentes React ou páginas Next.js
- Implementando busca de dados (lado do cliente ou do servidor)
- Revisando código para problemas de desempenho
- Refatorando código React/Next.js existente
- Otimizando tamanho do bundle ou tempos de carregamento

## Categorias de Regras por Prioridade

| Prioridade | Categoria | Impacto | Prefixo |
|----------|----------|--------|---------|
| 1 | Eliminar Cascadas | CRÍTICO | `async-` |
| 2 | Otimização de Tamanho do Bundle | CRÍTICO | `bundle-` |
| 3 | Desempenho do Lado do Servidor | ALTO | `server-` |
| 4 | Busca de Dados do Lado do Cliente | MÉDIO-ALTO | `client-` |
| 5 | Otimização de Re-renderização | MÉDIO | `rerender-` |
| 6 | Desempenho de Renderização | MÉDIO | `rendering-` |
| 7 | Desempenho de JavaScript | BAJO-MÉDIO | `js-` |
| 8 | Padrões Avançados | BAIXO | `advanced-` |

## Referência Rápida

### 1. Eliminar Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condições síncronas baratas antes de aguardar flags ou valores remotos
- `async-defer-await` - Mova await para branches onde realmente é usado
- `async-parallel` - Use Promise.all() para operações independentes
- `async-dependencies` - Use better-all para dependências parciais
- `async-api-routes` - Inicie promessas cedo, aguarde tarde em rotas de API
- `async-suspense-boundaries` - Use Suspense para transmitir conteúdo

### 2. Otimização de Tamanho do Bundle (CRÍTICO)

- `bundle-barrel-imports` - Importe diretamente, evite arquivos barrel
- `bundle-analyzable-paths` - Prefira caminhos de importação e sistema de arquivos estaticamente analisáveis para evitar bundles e rastros amplos
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carregue analytics/logging após hidratação
- `bundle-conditional` - Carregue módulos apenas quando o recurso for ativado
- `bundle-preload` - Pré-carregue em hover/foco para velocidade percebida

### 3. Desempenho do Lado do Servidor (ALTO)

- `server-auth-actions` - Autentique ações de servidor como rotas de API
- `server-cache-react` - Use React.cache() para deduplicação por requisição
- `server-cache-lru` - Use cache LRU para cache entre requisições
- `server-dedup-props` - Evite serialização duplicada em props de RSC
- `server-hoist-static-io_` - Eleve I/O estático (fontes, logotipos) a nível de módulo
- `server-no-shared-module-state` - Evite estado de requisição mutável a nível de módulo em RSC/SSR
- `server-serialization` - Minimize dados passados a componentes cliente
- `server-parallel-fetching` - Estruture componentes para paralelizar buscas
- `server-parallel-nested-fetching_` - Encadeie buscas aninhadas por item em Promise.all
- `server-after-nonblocking` - Use after() para operações não bloqueantes

### 4. Busca de Dados do Lado do Cliente (MÉDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicação automática de requisições
- `client-event-listeners` - Deduplique ouvintes de eventos globais
- `client-passive-event-listeners` - Use ouvintes passivos para scroll
- `client-localstorage-schema` - Versione e minimize dados do localStorage

### 5. Otimização de Re-renderização (MÉDIO)

- `rerender-defer-reads` - Não se inscreva em estado usado apenas em callbacks
- `rerender-memo` - Extraia trabalho caro em componentes memoizados
- `rerender-memo-with-default-value` - Eleve props padrão não primitivos
- `rerender-dependencies` - Use dependências primitivas em efeitos
- `rerender-derived-state` - Inscreva-se em booleanos derivados, não em valores brutos
- `rerender-derived-state-no-effect_` - Derive estado durante renderização, não em efeitos
- `rerender-functional-setstate` - Use setState funcional para callbacks estáveis
- `rerender-lazy-state-init` - Passe função para useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks com dependências independentes
- `rerender-move-effect-to-event` - Coloque lógica de interação em manipuladores de eventos
- `rerender-transitions` - Use startTransition para atualizações não urgentes
- `rerender-use-deferred-value` - Diferencie renderizações caras para manter entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitórios frequentes
- `rerender-no-inline-components` - Não defina componentes dentro de componentes

### 6. Desempenho de Renderização (MÉDIO)

- `rendering-animate-svg-wrapper` - Anime contêiner div, não elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas longas
- `rendering-hoist-jsx` - Extraia JSX estático fora de componentes
- `rendering-svg-precision` - Reduza precisão de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script em linha para dados apenas de cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternário, não && para condicionais
- `rendering-usetransition-loading` - Prefira useTransition para estado de carregamento
- `rendering-resource-hints` - Use dicas de recursos do React DOM para pré-carregamento
- `rendering-script-defer-async` - Use defer ou async em tags script

### 7. Desempenho de JavaScript (BAJO-MÉDIO)

- `js-batch-dom-css` - Agrupe mudanças CSS via classes ou cssText
- `js-index-maps` - Construa Map para buscas repetidas
- `js-cache-property-access` - Guarde propriedades de objetos em cache em loops
- `js-cache-function-results` - Guarde resultados de funções em cache em Map de nível de módulo
- `js-cache-storage` - Guarde leituras de localStorage/sessionStorage em cache
- `js-combine-iterations` - Combine múltiplos filter/map em um loop
- `js-length-check-first` - Verifique comprimento do array antes de comparação cara
- `js-early-exit` - Retorne cedo de funções
- `js-hoist-regexp_` - Eleve criação de RegExp fora de loops
- `js-min-max-loop` - Use loop para min/max em vez de sort
- `js-set-map-lookups` - Use Set/Map para buscas O(1)
- `js-tosorted-immutable` - Use toSorted() para imutabilidade
- `js-flatmap-filter` - Use flatMap para mapear e filtrar em um passo
- `js-request-idle-callback` - Diferencie trabalho não crítico ao tempo ocioso do navegador

### 8. Padrões Avançados (BAIXO)

- `advanced-effect-event-deps` - Não coloque resultados de `useEffectEvent` em dependências de efeito
- `advanced-event-handler-refs` - Armazene manipuladores de eventos em refs
- `advanced-init-once` - Inicialize aplicativo uma vez por carregamento de aplicativo
- `advanced-use-latest` - useLatest para refs de callback estáveis

## Como Usar

Leia arquivos de regras individuais para explicações detalhadas e exemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada arquivo de regra contém:

- Explicação breve de por que é importante
- Exemplo de código incorreto com explicação
- Exemplo de código correto com explicação
- Contexto adicional e referências

## Documento Completo Compilado

Para o guia completo com todas as regras expandidas: `AGENTS.md`
