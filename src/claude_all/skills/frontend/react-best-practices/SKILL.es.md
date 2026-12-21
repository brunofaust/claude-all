---
name: vercel-react-best-practices
description: >-
  Directrices de rendimiento de React y Next.js de Vercel. Usa al escribir, revisar o refactorizar código React/Next.js para renderización, obtención de datos o tamaño del paquete.
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y generación de código.

## Cuándo Aplicar

Consulta estas directrices cuando:
- Escribir nuevos componentes React o páginas Next.js
- Implementar obtención de datos (lado del cliente o del servidor)
- Revisar código en busca de problemas de rendimiento
- Refactorizar código React/Next.js existente
- Optimizar tamaño del paquete o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminar Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Paquete | CRÍTICO | `bundle-` |
| 3 | Rendimiento del Lado del Servidor | ALTO | `server-` |
| 4 | Obtención de Datos del Lado del Cliente | MEDIA-ALTA | `client-` |
| 5 | Optimización de Re-renderizado | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderizado | MEDIO | `rendering-` |
| 7 | Rendimiento JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminar Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifica condiciones síncronas baratas antes de esperar valores remotos o flags
- `async-defer-await` - Mueve el await a ramas donde se usa realmente
- `async-parallel` - Usa Promise.all() para operaciones independientes
- `async-dependencies` - Usa better-all para dependencias parciales
- `async-api-routes` - Inicia promesas temprano, espera tarde en rutas de API
- `async-suspense-boundaries` - Usa Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importa directamente, evita archivos barrel
- `bundle-analyzable-paths` - Prefiere caminos de importación y de sistema de archivos estáticamente analizables para evitar paquetes amplios y traces
- `bundle-dynamic-imports` - Usa next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carga analytics/logging después de la hidratación
- `bundle-conditional` - Carga módulos solo cuando la función está activada
- `bundle-preload` - Pre-carga al pasar/enfocar el mouse para velocidad percibida

### 3. Rendimiento del Lado del Servidor (ALTO)

- `server-auth-actions` - Autentica acciones de servidor como rutas de API
- `server-cache-react` - Usa React.cache() para deduplicación por solicitud
- `server-cache-lru` - Usa caché LRU para caché entre solicitudes
- `server-dedup-props` - Evita serialización duplicada en props RSC
- `server-hoist-static-io` - Eleva I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evita estado de solicitud mutable a nivel de módulo en RSC/SSR
- `server-serialization` - Minimiza datos pasados a componentes de cliente
- `server-parallel-fetching` - Reestructura componentes para paralelizar búsquedas
- `server-parallel-nested-fetching` - Encadena búsquedas anidadas por elemento en Promise.all
- `server-after-nonblocking` - Usa after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIA-ALTA)

- `client-swr-dedup` - Usa SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Elimina duplicidad de oyentes de eventos globales
- `client-passive-event-listeners` - Usa oyentes pasivos para scroll
- `client-localstorage-schema` - Versione y minimiza datos de localStorage

### 5. Optimización de Re-renderizado (MEDIO)

- `rerender-defer-reads` - No te suscribas a estado usado solo en callbacks
- `rerender-memo` - Extrae trabajo costoso en componentes memoizados
- `rerender-memo-with-default-value` - Eleva props no primitivas por defecto
- `rerender-dependencies` - Usa dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbete a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Deriva estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Usa setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pasa función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evita memo para primitivos simples
- `rerender-split-combined-hooks` - Divide hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloca lógica de interacción en controladores de evento
- `rerender-transitions` - Usa startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferir renderizaciones costosas para mantener entrada responsiva
- `rerender-use-ref-transient-values` - Usa refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defines componentes dentro de componentes

### 6. Rendimiento de Renderizado (MEDIO)

- `rendering-animate-svg-wrapper` - Anima div envoltor, no elemento SVG
- `rendering-content-visibility` - Usa content-visibility para listas largas
- `rendering-hoist-jsx` - Extrae JSX estático fuera de componentes
- `rendering-svg-precision` - Reduce precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Usa script en línea para datos solo de cliente
- `rendering-hydration-suppress-warning` - Suprime discrepancias esperadas
- `rendering-activity` - Usa componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Usa ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiere useTransition para estado de carga
- `rendering-resource-hints` - Usa pistas de recursos de React DOM para pre-carga
- `rendering-script-defer-async` - Usa defer o async en etiquetas script

### 7. Rendimiento JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupa cambios CSS mediante clases o cssText
- `js-index-maps` - Construye Map para búsquedas repetidas
- `js-cache-property-access` - Almacena propiedades de objetos en caché en bucles
- `js-cache-function-results` - Almacena resultados de función en caché en Map de nivel de módulo
- `js-cache-storage` - Almacena lecturas de localStorage/sessionStorage en caché
- `js-combine-iterations` - Combina múltiples filter/map en un bucle
- `js-length-check-first` - Verifica longitud del arreglo antes de comparación costosa
- `js-early-exit` - Retorna temprano de funciones
- `js-hoist-regexp` - Eleva creación de RegExp fuera de bucles
- `js-min-max-loop` - Usa bucle para min/max en lugar de ordenar
- `js-set-map-lookups` - Usa Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Usa toSorted() para inmutabilidad
- `js-flatmap-filter` - Usa flatMap para mapear y filtrar en un paso
- `js-request-idle-callback` - Diferir trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No coloques resultados de `useEffectEvent` en deps de efectos
- `advanced-event-handler-refs` - Almacena controladores de evento en refs
- `advanced-init-once` - Inicializa la app una vez por carga de app
- `advanced-use-latest` - useLatest para refs de callback estables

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

## Documento Compilado Completo

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
