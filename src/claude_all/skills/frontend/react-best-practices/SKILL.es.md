---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Usa al escribir, revisar o refactorizar código React/Next.js para renderizado, obtención de datos o tamaño del paquete."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar refactorización automatizada y generación de código.

## Cuándo Aplicar

Consulta estas directrices cuando:
- Escribiendo nuevos componentes React o páginas Next.js
- Implementando obtención de datos (lado cliente o lado servidor)
- Revisando código en busca de problemas de rendimiento
- Refactorizando código React/Next.js existente
- Optimizando tamaño del paquete o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Paquete | CRÍTICO | `bundle-` |
| 3 | Rendimiento Server-Side | ALTO | `server-` |
| 4 | Obtención de Datos Client-Side | MEDIA-ALTA | `client-` |
| 5 | Optimización de Re-render | MEDIA | `rerender-` |
| 6 | Rendimiento de Renderizado | MEDIA | `rendering-` |
| 7 | Rendimiento de JavaScript | BAJO-MEDIA | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifica condiciones baratas síncronas antes de esperar flags o valores remotos
- `async-defer-await` - Mueve await a ramas donde se usan realmente
- `async-parallel` - Usa Promise.all() para operaciones independientes
- `async-dependencies` - Usa better-all para dependencias parciales
- `async-api-routes` - Inicia promesas temprano, espera tarde en rutas de API
- `async-suspense-boundaries` - Usa Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importa directamente, evita archivos barrel
- `bundle-analyzable-paths` - Prefiere rutas de importación y sistema de archivos estáticamente analizables para evitar paquetes amplos y traces
- `bundle-dynamic-imports` - Usa next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carga analytics/logging después de la hidratación
- `bundle-conditional` - Carga módulos solo cuando la característica se activa
- `bundle-preload` - Precarga en hover/foco para velocidad percibida

### 3. Rendimiento Server-Side (ALTO)

- `server-auth-actions` - Autentica acciones de servidor como rutas de API
- `server-cache-react` - Usa React.cache() para deduplicación por solicitud
- `server-cache-lru` - Usa caché LRU para caché entre solicitudes
- `server-dedup-props` - Evita serialización duplicada en props RSC
- `server-hoist-static-io` - Eleva I/O estático (fuentes, logos) a nivel de módulo
- `server-no-shared-module-state` - Evita estado de solicitud mutable a nivel de módulo en RSC/SSR
- `server-serialization` - Minimiza datos pasados a componentes de cliente
- `server-parallel-fetching` - Reestructura componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadena obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Usa after() para operaciones no bloqueantes

### 4. Obtención de Datos Client-Side (MEDIA-ALTA)

- `client-swr-dedup` - Usa SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplica escuchadores de eventos globales
- `client-passive-event-listeners` - Usa escuchadores pasivos para scroll
- `client-localstorage-schema` - Versiona y minimiza datos de localStorage

### 5. Optimización de Re-render (MEDIA)

- `rerender-defer-reads` - No te suscribas a estado usado solo en callbacks
- `rerender-memo` - Extrae trabajo caro en componentes memoizados
- `rerender-memo-with-default-value` - Eleva defaults no primitivos
- `rerender-dependencies` - Usa dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbete a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Deriva estado durante el render, no en efectos
- `rerender-functional-setstate` - Usa setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pasa función a useState para valores caros
- `rerender-simple-expression-in-memo` - Evita memo para primitivos simples
- `rerender-split-combined-hooks` - Divide hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloca lógica de interacción en manejadores de evento
- `rerender-transitions` - Usa startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferir renderizaciones caras para mantener entrada responsiva
- `rerender-use-ref-transient-values` - Usa refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defines componentes dentro de componentes

### 6. Rendimiento de Renderizado (MEDIA)

- `rendering-animate-svg-wrapper` - Anima div wrapper, no elemento SVG
- `rendering-content-visibility` - Usa content-visibility para listas largas
- `rendering-hoist-jsx` - Extrae JSX estático fuera de componentes
- `rendering-svg-precision` - Reduce precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Usa script inline para datos solo de cliente
- `rendering-hydration-suppress-warning` - Suprime incompatibilidades esperadas
- `rendering-activity` - Usa componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Usa ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiere useTransition para estado de carga
- `rendering-resource-hints` - Usa resource hints de React DOM para precarga
- `rendering-script-defer-async` - Usa defer o async en etiquetas de script

### 7. Rendimiento de JavaScript (BAJO-MEDIA)

- `js-batch-dom-css` - Agrupa cambios CSS vía clases o cssText
- `js-index-maps` - Construye Map para búsquedas repetidas
- `js-cache-property-access` - Cachea propiedades de objetos en bucles
- `js-cache-function-results` - Cachea resultados de funciones en Map a nivel de módulo
- `js-cache-storage` - Cachea lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combina múltiples filter/map en un bucle
- `js-length-check-first` - Verifica longitud de array antes de comparación cara
- `js-early-exit` - Retorna temprano de funciones
- `js-hoist-regexp` - Eleva creación de RegExp fuera de bucles
- `js-min-max-loop` - Usa bucle para min/max en vez de sort
- `js-set-map-lookups` - Usa Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Usa toSorted() para inmutabilidad
- `js-flatmap-filter` - Usa flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferencia trabajo no crítico a tiempo libre del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No pongas resultados de `useEffectEvent` en deps de efecto
- `advanced-event-handler-refs` - Almacena manejadores de evento en refs
- `advanced-init-once` - Inicializa app una vez por carga de app
- `advanced-use-latest` - useLatest para callbacks de ref estables

## Cómo Usar

Lee archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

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
