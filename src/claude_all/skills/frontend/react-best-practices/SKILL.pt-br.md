---
name: vercel-react-best-practices
description: "Diretrizes de desempenho de React e Next.js da Vercel. Use ao escrever, revisar ou refatorar código React/Next.js para renderização, busca de dados ou tamanho do pacote."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Melhores Práticas React da Vercel

Guia abrangente de otimização de desempenho para aplicações React e Next.js, mantido pela Vercel. Contém 70 regras em 8 categorias, priorizadas por impacto para guiar refatoração automatizada e geração de código.

## Quando Aplicar

Consulte estas diretrizes quando:
- Escrever novos componentes React ou páginas Next.js
- Implementar busca de dados (lado do navegador ou do servidor)
- Revisar código em busca de problemas de desempenho
- Refatorar código React/Next.js existente
- Otimizar tamanho do pacote ou tempos de carregamento

## Categorias de Regras por Prioridade

| Prioridade | Categoria | Impacto | Prefixo |
| ---------- | --------- | ------- | ------- |
| 1 | Eliminando Cascatas | CRÍTICO | `async-` |
| 2 | Otimização de Tamanho do Pacote | CRÍTICO | `bundle-` |
| 3 | Desempenho Lado do Servidor | ALTA | `server-` |
| 4 | Busca de Dados Lado do Navegador | MÉDIO-ALTA | `client-` |
| 5 | Otimização de Re-renderização | MÉDIO | `rerender-` |
| 6 | Desempenho de Renderização | MÉDIO | `rendering-` |
| 7 | Desempenho de JavaScript | BAIXO-MÉDIO | `js-` |
| 8 | Padrões Avançados | BAIXA | `advanced-` |

## Referência Rápida

### 1. Eliminando Cascatas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condições síncronas baratas antes de aguardar flags ou valores remotos
- `async-defer-await` - Mova o await para branches onde é realmente usado
- `async-parallel` - Use Promise.all() para operações independentes
- `async-dependencies` - Use better-all para dependências parciais
- `async-api-routes` - Inicie promessas cedo, aguarde tarde em rotas de API
- `async-suspense-boundaries` - Use Suspense para transmitir conteúdo

### 2. Otimização de Tamanho do Pacote (CRÍTICO)

- `bundle-barrel-imports` - Importe diretamente, evite arquivos barrel
- `bundle-analyzable-paths` - Prefira caminhos de importação e sistema de arquivos estaticamente analizáveis para evitar pacotes amplos e traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carregue analytics/logging após hidratação
- `bundle-conditional` - Carregue módulos apenas quando um recurso é ativado
- `bundle-preload` - Pré-carregue em hover/foco para percepção de velocidade

### 3. Desempenho Lado do Servidor (ALTA)

- `server-auth-actions` - Autentique ações de servidor como rotas de API
- `server-cache-react` - Use React.cache() para deduplicação por requisição
- `server-cache-lru` - Use cache LRU para cache entre requisições
- `server-dedup-props` - Evite duplicata de serialização em props RSC
- `server-hoist-static-io` - Eleve I/O estático (fontes, logotipos) para nível de módulo
- `server-no-shared-module-state` - Evite estado mutável compartilhado de requisição em nível de módulo em RSC/SSR
- `server-serialization` - Minimize dados passados para componentes do navegador
- `server-parallel-fetching` - Reestruture componentes para paralelizar buscas
- `server-parallel-nested-fetching`: Encadeie buscas aninhadas por item em Promise.all
- `server-after-nonblocking` - Use after() para operações não bloqueantes

### 4. Busca de Dados Lado do Navegador (MÉDIO-ALTA)

- `client-swr-dedup` - Use SWR para deduplicação automática de requisições
- `client-event-listeners` - Deduplique ouvintes de evento globais
- `client-passive-event-listeners` - Use ouvintes passivos para scroll
- `client-localstorage-schema` - Versione e minimize dados do localStorage

### 5. Otimização de Re-renderização (MÉDIO)

- `rerender-defer-reads` - Não assine a estado usado apenas em callbacks
- `rerender-memo` - Extraia trabalho caro em componentes memoizados
- `rerender-memo-with-default-value` - Eleve props não primitivos padrão
- `rerender-dependencies` - Use dependências primitivas em efeitos
- `rerender-derived-state` - Assine booleanos derivados, não valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante renderização, não em efeitos
- `rerender-functional-setstate` - Use setState funcional para callbacks estáveis
- `rerender-lazy-state-init` - Passe função para useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks com dependências independentes
- `rerender-move-effect-to-event` - Coloque lógica de interação em manipuladores de evento
- `rerender-transitions` - Use startTransition para atualizações não urgentes
- `rerender-use-deferred-value` - Adie renderizações caras para manter entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitórios frequentes
- `rerender-no-inline-components` - Não defina componentes dentro de componentes

### 6. Desempenho de Renderização (MÉDIO)

- `rendering-animate-svg-wrapper` - Anime div wrapper, não elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas longas
- `rendering-hoist-jsx` - Extraia JSX estático fora de componentes
- `rendering-svg-precision` - Reduza precisão de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script inline para dados apenas do navegador
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use Activity component para mostrar/ocultar
- `rendering-conditional-render` - Use ternário, não && para condicionais
- `rendering-usetransition-loading` - Prefira useTransition para estado de carregamento
- `rendering-resource-hints` - Use resource hints do React DOM para pré-carregamento
- `rendering-script-defer-async` - Use defer ou async em tags script

### 7. Desempenho de JavaScript (BAIXO-MÉDIO)

- `js-batch-dom-css` - Agrupe mudanças CSS via classes ou cssText
- `js-index-maps` - Construa Map para buscas repetidas
- `js-cache-property-access` - Cacheie acesso a propriedades de objetos em loops
- `js-cache-function-results` - Cacheie resultados de funções em Map de nível de módulo
- `js-cache-storage` - Cacheie leituras de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiplos filter/map em um loop
- `js-length-check-first` - Verifique comprimento de array antes de comparação cara
- `js-early-exit` - Retorne cedo de funções
- `js-hoist-regexp` - Eleve criação de RegExp fora de loops
- `js-min-max-loop` - Use loop para min/máximo em vez de sort
- `js-set-map-lookups` - Use Set/Map para buscas O(1)
- `js-tosorted-immutable` - Use toSorted() para imutabilidade
- `js-flatmap-filter` - Use flatMap para mapear e filtrar em uma passagem
- `js-request-idle-callback` - Adie trabalho não crítico para tempo ocioso do navegador

### 8. Padrões Avançados (BAIXA)

- `advanced-effect-event-deps` - Não coloque resultados de `useEffectEvent` em deps de efeito
- `advanced-event-handler-refs` - Armazene manipuladores de evento em refs
- `advanced-init-once` - Inicialize app uma vez por carregamento de app
- `advanced-use-latest` - useLatest para refs de callback estáveis

## Como Usar

Leia arquivos de regras individuais para explicações detalhadas e exemplos de código:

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
