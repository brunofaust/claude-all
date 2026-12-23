---
name: vercel-react-best-practices
description: "Directrices de rendimiento React y Next.js de Vercel. Usar al escribir, revisar o refactorizar código React/Next.js para renderización, data fetching o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar refactorización automatizada y generación de código.

## Cuándo Aplicar

Referencie estas directrices cuando:
- Escribiendo nuevos componentes React o páginas Next.js
- Implementando data fetching (client o server-side)
- Revisando código por problemas de rendimiento
- Refactorizando código React/Next.js existente
- Optimizando tamaño del bundle o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Waterfalls | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Bundle | CRÍTICO | `bundle-` |
| 3 | Rendimiento Server-Side | ALTO | `server-` |
| 4 | Data Fetching Client-Side | MEDIO-ALTO | `client-` |
| 5 | Optimización de Re-render | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIO | `rendering-` |
| 7 | Rendimiento JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Waterfalls (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condiciones sync baratas antes de await en flags o valores remotos
- `async-defer-await` - Mueva await a branches donde realmente se usa
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promises temprano, await tarde en API routes
- `async-suspense-boundaries` - Use Suspense para streaming de contenido

### 2. Optimización de Tamaño del Bundle (CRÍTICO)

- `bundle-barrel-imports` - Importe directamente, evite barrel files
- `bundle-analyzable-paths` - Prefiera paths de import y file-system estáticamente analizados para evitar bundles y traces amplios
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue analytics/logging después de hidratación
- `bundle-conditional` - Cargue módulos solo cuando feature activada
- `bundle-preload` - Preload en hover/focus para velocidad percibida

### 3. Rendimiento Server-Side (ALTO)

- `server-auth-actions` - Autentique server actions como API routes
- `server-cache-react` - Use React.cache() para deduplicación por-request
- `server-cache-lru` - Use cache LRU para caching cross-request
- `server-dedup-props` - Evite serialización duplicada en props RSC
- `server-hoist-static-io` - Eleve I/O estático (fonts, logos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado mutable de request a nivel de módulo en RSC/SSR
- `server-serialization` - Minimice datos pasados a client components
- `server-parallel-fetching` - Reestructure componentes para paralelizar fetches
- `server-parallel-nested-fetching` - Encadene fetches anidados por item en Promise.all
- `server-after-nonblocking` - Use after() para operaciones non-blocking

### 4. Data Fetching Client-Side (MEDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicación automática de requests
- `client-event-listeners` - Deduplique global event listeners
- `client-passive-event-listeners` - Use passive listeners para scroll
- `client-localstorage-schema` - Versione y minimice datos localStorage

### 5. Optimización de Re-render (MEDIO)

- `rerender-defer-reads` - No se suscriba a estado solo usado en callbacks
- `rerender-memo` - Extraiga trabajo caro en componentes memoizados
- `rerender-memo-with-default-value` - Eleve default props no-primitivas
- `rerender-dependencies` - Use dependencias primitivas en effects
- `rerender-derived-state` - Suscríbase a booleanos derivados, no valores crudos
- `rerender-derived-state-no-effect` - Derive estado durante render, no effects
- `rerender-functional-setstate` - Use functional setState para callbacks estables
- `rerender-lazy-state-init` - Pase función a useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloque lógica de interacción en event handlers
- `rerender-transitions` - Use startTransition para updates no-urgentes
- `rerender-use-deferred-value` - Aplaze renders caros para mantener input responsivo
- `rerender-use-ref-transient-values` - Use refs para valores transientes frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIO)

- `rendering-animate-svg-wrapper` - Anime div wrapper, no elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use inline script para datos client-only
- `rendering-hydration-suppress-warning` - Suprima mismatches esperados
- `rendering-activity` - Use componente Activity para show/hide
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de loading
- `rendering-resource-hints` - Use React DOM resource hints para preloading
- `rendering-script-defer-async` - Use defer o async en script tags

### 7. Rendimiento JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupe cambios CSS via clases o cssText
- `js-index-maps` - Construya Map para lookups repetidos
- `js-cache-property-access` - Cache propiedades de objeto en loops
- `js-cache-function-results` - Cache resultados de función en Map de nivel de módulo
- `js-cache-storage` - Cache lecturas localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un loop
- `js-length-check-first` - Verifique length del array antes de comparación cara
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp` - Eleve creación de RegExp fuera de loops
- `js-min-max-loop` - Use loop para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para lookups O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para map y filter en una pasada
- `js-request-idle-callback` - Aplaze trabajo no-crítico a idle time del browser

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No ponga resultados de `useEffectEvent` en deps de effect
- `advanced-event-handler-refs` - Almacene event handlers en refs
- `advanced-init-once` - Inicialice app una vez por app load
- `advanced-use-latest` - useLatest para refs de callback estables

## Cómo Usar

Lea archivos de regla individuales para explicaciones detalladas y ejemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada archivo de regla contiene:
- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Compilado Completo

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
