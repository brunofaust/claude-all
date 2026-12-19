---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Use al escribir, revisar o refactorizar código React/Next.js para renderizado, obtención de datos o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar refactorización automatizada y generación de código.

## Cuándo Aplicar

Consulte estas directrices cuando:
- Escribir nuevos componentes React o páginas Next.js
- Implementar obtención de datos (del navegador o del servidor)
- Revisar código en busca de problemas de rendimiento
- Refactorizar código React/Next.js existente
- Optimizar tamaño del bundle o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascadas en Agua | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Bundle | CRÍTICO | `bundle-` |
| 3 | Rendimiento Server-Side | ALTO | `server-` |
| 4 | Obtención de Datos Client-Side | MEDIO-ALTO | `client-` |
| 5 | Optimización de Re-render | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIO | `rendering-` |
| 7 | Rendimiento JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas en Agua (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condiciones síncronas baratas antes de esperar flags o valores remotos
- `async-defer-await` - Mueva el await a las ramas donde se usa realmente
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promesas temprano, espere tarde en rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización de Tamaño del Bundle (CRÍTICO)

- `bundle-barrel-imports` - Importe directamente, evite archivos de barril
- `bundle-analyzable-paths` - Prefiera rutas de importación y sistema de archivos estáticamente analizables para evitar bundles amplios y traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue analytics/logging después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando se active una característica
- `bundle-preload` - Precargue al pasar el mouse/foco para velocidad percibida

### 3. Rendimiento Server-Side (ALTO)

- `server-auth-actions` - Autentique server actions como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite duplicación de serialización en props RSC
- `server-hoist-static-io` - Eleve I/O estático (fuentes, logos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado mutable de nivel de módulo por solicitud en RSC/SSR
- `server-serialization` - Minimice datos pasados a componentes del navegador
- `server-parallel-fetching` - Estructure componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadene obtenciones anidadas por ítem en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de Datos Client-Side (MEDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplique oyentes globales de eventos
- `client-passive-event-listeners` - Use oyentes pasivos para scroll
- `client-localstorage-schema` - Versione y minimice datos del localStorage

### 5. Optimización de Re-render (MEDIO)

- `rerender-defer-reads` - No se suscriba a estado usado solo en callbacks
- `rerender-memo` - Extraiga trabajo costoso a componentes memoizados
- `rerender-memo-with-default-value` - Eleve valores predeterminados no primitivos
- `rerender-dependencies` - Use dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Use setState funcional para callbacks estables
- `rerender-lazy-state-init` - Use función en useState para valores costosos
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloque lógica de interacción en controladores de evento
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferé renderizados costosos para mantener la entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIO)

- `rendering-animate-svg-wrapper` - Anime div wrapper, no elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo-navegador
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de carga
- `rendering-resource-hints` - Use sugerencias de recurso React DOM para precarga
- `rendering-script-defer-async` - Use defer o async en etiquetas de script

### 7. Rendimiento JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupe cambios CSS mediante estilos CSS o cssText
- `js-index-maps` - Construya Map para búsquedas repetidas
- `js-cache-property-access` - Almacene en caché acceso a propiedades de objetos en bucles
- `js-cache-function-results` - Almacene en caché resultados de función en Map de nivel de módulo
- `js-cache-storage` - Almacene en caché lecturas localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un bucle
- `js-length-check-first` - Verifique longitud de array antes de comparación costosa
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp` - Eleve creación de RegExp fuera de bucles
- `js-min-max-loop` - Use bucle para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferé trabajo no crítico a tiempo ocioso del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No coloque resultados de `useEffectEvent` en dependencias de efecto
- `advanced-event-handler-refs` - Almacene controladores de evento en refs
- `advanced-init-once` - Inicialice app una vez por carga de app
- `advanced-use-latest` - useLatest para callbacks de ref estables

## Cómo Usar

Lea archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada archivo de regla contiene:
- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
