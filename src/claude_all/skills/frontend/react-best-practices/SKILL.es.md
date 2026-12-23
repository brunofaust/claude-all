---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Use al escribir, revisar o refactorizar código React/Next.js para renderización, obtención de datos o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar refactorización automatizada y generación de código.

## Cuándo Aplicar

Consulte estas directrices cuando:
- Escribir nuevos componentes React o páginas Next.js
- Implementar obtención de datos (lado del cliente o del servidor)
- Revisar código en busca de problemas de rendimiento
- Refactorizar código React/Next.js existente
- Optimizar tamaño del bundle o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascadas | CRITICAL | `async-` |
| 2 | Optimización de Tamaño del Bundle | CRITICAL | `bundle-` |
| 3 | Rendimiento del Lado del Servidor | HIGH | `server-` |
| 4 | Obtención de Datos del Lado del Cliente | MEDIUM-HIGH | `client-` |
| 5 | Optimización de Re-render | MEDIUM | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIUM | `rendering-` |
| 7 | Rendimiento de JavaScript | LOW-MEDIUM | `js-` |
| 8 | Patrones Avanzados | LOW | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRITICAL)

- `async-cheap-condition-before-await` - Verifique condiciones sincrónicas baratas antes de esperar banderas o valores remotos
- `async-defer-await` - Mueva el await a las ramas donde se usa realmente
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promesas temprano, espere tarde en rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización de Tamaño del Bundle (CRITICAL)

- `bundle-barrel-imports` - Importe directamente, evite archivos de barril
- `bundle-analyzable-paths` - Prefiera rutas de importación y sistema de archivos estáticamente analizables para evitar bundles amplios y traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue analytics/logging después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando la característica esté activada
- `bundle-preload` - Precargue en hover/foco para velocidad percibida

### 3. Rendimiento del Lado del Servidor (HIGH)

- `server-auth-actions` - Autentique acciones del servidor como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite serialización duplicada en props RSC
- `server-hoist-static-io` - Mueva I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado de nivel de módulo mutable de solicitud en RSC/SSR
- `server-serialization` - Minimice datos pasados a componentes del cliente
- `server-parallel-fetching` - Estructure componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadene obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIUM-HIGH)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Elimine duplicados de escuchadores globales de eventos
- `client-passive-event-listeners` - Use escuchadores pasivos para scroll
- `client-localstorage-schema` - Versione y minimice datos del localStorage

### 5. Optimización de Re-render (MEDIUM)

- `rerender-defer-reads` - No se suscriba a estado usado solo en callbacks
- `rerender-memo` - Extraiga trabajo costoso en componentes memoizados
- `rerender-memo-with-default-value` - Eleve defaults no primitivos
- `rerender-dependencies` - Use dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante el render, no en efectos
- `rerender-functional-setstate` - Use setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pase función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Separe hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloque lógica de interacción en controladores de evento
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferencie renders costosos para mantener entrada receptiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIUM)

- `rendering-animate-svg-wrapper` - Anime contenedor div, no elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo del cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de carga
- `rendering-resource-hints` - Use sugerencias de recursos de React DOM para precarga
- `rendering-script-defer-async` - Use defer o async en etiquetas de script

### 7. Rendimiento de JavaScript (LOW-MEDIUM)

- `js-batch-dom-css` - Agrupe cambios CSS mediante clases o cssText
- `js-index-maps` - Construya Map para búsquedas repetidas
- `js-cache-property-access` - Almacene en caché propiedades de objetos en bucles
- `js-cache-function-results` - Almacene en caché resultados de función en Map a nivel de módulo
- `js-cache-storage` - Almacene en caché lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un bucle
- `js-length-check-first` - Verifique longitud del array antes de comparación costosa
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp` - Mueva creación de RegExp fuera de bucles
- `js-min-max-loop` - Use bucle para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en un paso
- `js-request-idle-callback` - Diferencie trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (LOW)

- `advanced-effect-event-deps` - No coloque resultados de `useEffectEvent` en dependencias de efecto
- `advanced-event-handler-refs` - Almacene controladores de evento en refs
- `advanced-init-once` - Inicialice app una vez por carga de app
- `advanced-use-latest` - useLatest para refs de callback estables

## Cómo Usar

Lea archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada archivo de regla contiene:

- Breve explicación de por qué es importante
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Compilado Completo

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
