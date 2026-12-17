---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Usa al escribir, revisar o refactorizar código React/Next.js para renderización, obtención de datos o tamaño del paquete."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo Aplicar

Consulta estas directrices cuando:
- Escribir nuevos componentes de React o páginas de Next.js
- Implementar obtención de datos (navegador o servidor)
- Revisar código en busca de problemas de rendimiento
- Refactorizar código React/Next.js existente
- Optimizar tamaño del paquete o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
| --------- | --------- | ------- | ------- |
| 1 | Eliminando Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Paquete | CRÍTICO | `bundle-` |
| 3 | Rendimiento Lado del Servidor | ALTA | `server-` |
| 4 | Obtención de Datos Lado del Navegador | MEDIO-ALTA | `client-` |
| 5 | Optimización de Re-renderización | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIO | `rendering-` |
| 7 | Rendimiento de JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifica condiciones síncronas baratas antes de esperar flags o valores remotos
- `async-defer-await` - Mueve el await a ramas donde se usa realmente
- `async-parallel` - Usa Promise.all() para operaciones independientes
- `async-dependencies` - Usa better-all para dependencias parciales
- `async-api-routes` - Inicia promesas temprano, espera tarde en rutas de API
- `async-suspense-boundaries` - Usa Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importa directamente, evita archivos barrel
- `bundle-analyzable-paths` - Prefiere rutas de importación y sistema de archivos estáticamente analizables para evitar paquetes amplos y traces
- `bundle-dynamic-imports` - Usa next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carga analytics/logging después de la hidratación
- `bundle-conditional` - Carga módulos solo cuando una característica se activa
- `bundle-preload` - Pre-carga en hover/foco para percepción de velocidad

### 3. Rendimiento Lado del Servidor (ALTA)

- `server-auth-actions` - Autentica acciones de servidor como rutas de API
- `server-cache-react` - Usa React.cache() para deduplicación por solicitud
- `server-cache-lru` - Usa cache LRU para caché entre solicitudes
- `server-dedup-props` - Evita serialización duplicada en props RSC
- `server-hoist-static-io` - Eleva I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evita estado mutável compartido de solicitud en nivel de módulo en RSC/SSR
- `server-serialization` - Minimiza datos pasados a componentes del navegador
- `server-parallel-fetching` - Reestructura componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadena obtenciones anidadas por item en Promise.all
- `server-after-nonblocking` - Usa after() para operaciones no bloqueantes

### 4. Obtención de Datos Lado del Navegador (MEDIO-ALTA)

- `client-swr-dedup` - Usa SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplica oyentes de evento globales
- `client-passive-event-listeners` - Usa oyentes pasivos para scroll
- `client-localstorage-schema` - Versiona y minimiza datos de localStorage

### 5. Optimización de Re-renderización (MEDIO)

- `rerender-defer-reads` - No te suscribas a estado usado solo en callbacks
- `rerender-memo` - Extrae trabajo costoso en componentes memoizados
- `rerender-memo-with-default-value` - Eleva props no primitivos por defecto
- `rerender-dependencies` - Usa dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbete a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Deriva estado durante la representación, no en efectos
- `rerender-functional-setstate` - Usa setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pasa función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evita memo para primitivos simples
- `rerender-split-combined-hooks` - Divide hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloca lógica de interacción en controladores de evento
- `rerender-transitions` - Usa startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferir renderizaciones costosas para mantener entrada responsiva
- `rerender-use-ref-transient-values` - Usa refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No definas componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIO)

- `rendering-animate-svg-wrapper` - Anima div wrapper, no elemento SVG
- `rendering-content-visibility` - Usa content-visibility para listas largas
- `rendering-hoist-jsx` - Extrae JSX estático fuera de componentes
- `rendering-svg-precision` - Reduce precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Usa script inline para datos solo del navegador
- `rendering-hydration-suppress-warning` - Suprime incompatibilidades esperadas
- `rendering-activity` - Usa Activity component para mostrar/ocultar
- `rendering-conditional-render` - Usa ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiere useTransition para estado de carga
- `rendering-resource-hints` - Usa resource hints de React DOM para pre-carga
- `rendering-script-defer-async` - Usa defer o async en etiquetas script

### 7. Rendimiento de JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupa cambios CSS vía reglas o cssText
- `js-index-maps` - Construye Map para búsquedas repetidas
- `js-cache-property-access` - Cachea acceso a propiedades de objetos en loops
- `js-cache-function-results` - Cachea resultados de funciones en Map de nivel de módulo
- `js-cache-storage` - Cachea lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combina múltiples filter/map en un loop
- `js-length-check-first` - Verifica longitud de array antes de comparación costosa
- `js-early-exit` - Retorna temprano de funciones
- `js-hoist-regexp` - Eleva creación de RegExp fuera de loops
- `js-min-max-loop` - Usa loop para min/máximo en lugar de sort
- `js-set-map-lookups` - Usa Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Usa toSorted() para inmutabilidad
- `js-flatmap-filter` - Usa flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferir trabajo no crítico a tiempo ocioso del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No pongas resultados de `useEffectEvent` en deps de efecto
- `advanced-event-handler-refs` - Almacena controladores de evento en refs
- `advanced-init-once` - Inicializa app una vez por carga de app
- `advanced-use-latest` - useLatest para refs de callback estables

## Cómo Usar

Lee los archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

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
