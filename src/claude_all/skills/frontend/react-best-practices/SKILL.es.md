---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Use al escribir, revisar o refactorizar código React/Next.js para renderización, obtención de datos o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo Aplicar

Consulte estas directrices cuando:
- Escribiendo nuevos componentes React o páginas Next.js
- Implementando obtención de datos (cliente o lado del servidor)
- Revisando código en busca de problemas de rendimiento
- Refactorizando código React/Next.js existente
- Optimizando el tamaño del paquete o los tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|---------|
| 1 | Eliminar Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño de Bundle | CRÍTICO | `bundle-` |
| 3 | Rendimiento del Lado del Servidor | ALTO | `server-` |
| 4 | Obtención de Datos del Lado del Cliente | MEDIO-ALTO | `client-` |
| 5 | Optimización de Re-renderizado | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderizado | MEDIO | `rendering-` |
| 7 | Rendimiento de JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminar Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condiciones sincrónicas baratas antes de esperar banderas o valores remotos
- `async-defer-await` - Mueva await a las ramas donde realmente se usa
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promesas temprano, espere tarde en rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización de Tamaño de Bundle (CRÍTICO)

- `bundle-barrel-imports` - Importe directamente, evite archivos barrel
- `bundle-analyzable-paths` - Prefiera rutas de importación y sistema de archivos estáticamente analizables para evitar bundles y rastros amplios
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue analytics/logging después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando la característica se active
- `bundle-preload` - Pre-cargue en hover/foco para velocidad percibida

### 3. Rendimiento del Lado del Servidor (ALTO)

- `server-auth-actions` - Autentique acciones de servidor como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite serialización duplicada en props de RSC
- `server-hoist-static-io` - Eleve I/O estática (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado de solicitud mutable a nivel de módulo en RSC/SSR
- `server-serialization` - Minimice datos pasados a componentes cliente
- `server-parallel-fetching` - Reestructura componentes para paralelizar obtenciones
- `server-parallel-nested-fetching_` - Encadene obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplique oyentes de eventos globales
- `client-passive-event-listeners` - Use oyentes pasivos para scroll
- `client-localstorage-schema` - Versione y minimice datos de localStorage

### 5. Optimización de Re-renderizado (MEDIO)

- `rerender-defer-reads` - No se suscriba a estado solo usado en devoluciones de llamada
- `rerender-memo` - Extraiga trabajo costoso en componentes memoizados
- `rerender-memo-with-default-value` - Eleve props predeterminados no primitivos
- `rerender-dependencies` - Use dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect_` - Derive estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Use setState funcional para devoluciones de llamada estables
- `rerender-lazy-state-init` - Pase una función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks con dependencias independientes
- `rerender-move-effect-to-event` - Ponga lógica de interacción en controladores de eventos
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferencie renderizados costosos para mantener la entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderizado (MEDIO)

- `rendering-animate-svg-wrapper` - Anime contenedor div, no elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo de cliente
- `rendering-hydration-suppress-warning` - Suprima discrepancies esperados
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de carga
- `rendering-resource-hints` - Use sugerencias de recursos de React DOM para pre-carga
- `rendering-script-defer-async` - Use defer o async en etiquetas script

### 7. Rendimiento de JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupe cambios CSS mediante clases o cssText
- `js-index-maps` - Construya Map para búsquedas repetidas
- `js-cache-property-access` - Guarde en caché propiedades de objetos en bucles
- `js-cache-function-results` - Guarde en caché resultados de funciones en Map a nivel de módulo
- `js-cache-storage` - Guarde en caché lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un bucle
- `js-length-check-first` - Verifique longitud de array antes de comparación costosa
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp_` - Eleve creación de RegExp fuera de bucles
- `js-min-max-loop` - Use bucle para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en un paso
- `js-request-idle-callback` - Diferencie trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No ponga resultados de `useEffectEvent` en dependencias de efecto
- `advanced-event-handler-refs` - Almacene controladores de eventos en refs
- `advanced-init-once` - Inicialice la aplicación una vez por carga de aplicación
- `advanced-use-latest` - useLatest para refs de devolución de llamada estables

## Cómo Usar

Lea archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada archivo de regla contiene:

- Explicación breve de por qué es importante
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
