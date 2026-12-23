---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Usa al escribir, revisar o refactorizar código React/Next.js para renderización, obtención de datos o tamaño del paquete."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar refactorización automatizada y generación de código.

## Cuándo Aplicar

Consulta estas directrices cuando:
- Escribir nuevos componentes de React o páginas de Next.js
- Implementar obtención de datos (cliente o servidor)
- Revisar código en busca de problemas de rendimiento
- Refactorizar código React/Next.js existente
- Optimizar tamaño del paquete o tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Paquete | CRÍTICO | `bundle-` |
| 3 | Rendimiento del Lado del Servidor | ALTO | `server-` |
| 4 | Obtención de Datos del Lado del Cliente | MEDIO-ALTO | `client-` |
| 5 | Optimización de Re-renderización | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIO | `rendering-` |
| 7 | Rendimiento JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifica condiciones síncronas baratas antes de esperar flags o valores remotos
- `async-defer-await` - Mueve el await a ramas donde se use realmente
- `async-parallel` - Usa Promise.all() para operaciones independientes
- `async-dependencies` - Usa better-all para dependencias parciales
- `async-api-routes` - Inicia promesas temprano, espera tarde en rutas de API
- `async-suspense-boundaries` - Usa Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importa directamente, evita archivos barrel
- `bundle-analyzable-paths` - Prefiere rutas de importación y sistema de archivos estáticamente analizables para evitar paquetes amplios y traces
- `bundle-dynamic-imports` - Usa next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carga analytics/logging después de la hidratación
- `bundle-conditional` - Carga módulos solo cuando la característica se active
- `bundle-preload` - Pre-carga en hover/foco para velocidad percibida

### 3. Rendimiento del Lado del Servidor (ALTO)

- `server-auth-actions` - Autentica acciones de servidor como rutas de API
- `server-cache-react` - Usa React.cache() para deduplicación por solicitud
- `server-cache-lru` - Usa caché LRU para caché entre solicitudes
- `server-dedup-props` - Evita serialización duplicada en props RSC
- `server-hoist-static-io` - Eleva I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evita estado mutable de solicitud en nivel de módulo en RSC/SSR
- `server-serialization` - Minimiza datos pasados a componentes cliente
- `server-parallel-fetching` - Estructura componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadena obtenciones anidadas por ítem en Promise.all
- `server-after-nonblocking` - Usa after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIO-ALTO)

- `client-swr-dedup` - Usa SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Elimina duplicación de escuchas de eventos globales
- `client-passive-event-listeners` - Usa escuchas pasivas para scroll
- `client-localstorage-schema` - Versiona y minimiza datos de localStorage

### 5. Optimización de Re-renderización (MEDIO)

- `rerender-defer-reads` - No te suscribas a estado usado solo en devoluciones de llamada
- `rerender-memo` - Extrae trabajo caro en componentes memoizados
- `rerender-memo-with-default-value` - Eleva props no primitivos predeterminados
- `rerender-dependencies` - Usa dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbete a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Deriva estado durante renderización, no en efectos
- `rerender-functional-setstate` - Usa setState funcional para devoluciones de llamada estables
- `rerender-lazy-state-init` - Pasa función a useState para valores caros
- `rerender-simple-expression-in-memo` - Evita memo para primitivos simples
- `rerender-split-combined-hooks` - Divide hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloca lógica de interacción en controladores de evento
- `rerender-transitions` - Usa startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferir renderizaciones caras para mantener la entrada responsiva
- `rerender-use-ref-transient-values` - Usa refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No definas componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIO)

- `rendering-animate-svg-wrapper` - Anima el div wrapper, no el elemento SVG
- `rendering-content-visibility` - Usa content-visibility para listas largas
- `rendering-hoist-jsx` - Extrae JSX estático fuera de componentes
- `rendering-svg-precision` - Reduce la precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Usa script en línea para datos solo del cliente
- `rendering-hydration-suppress-warning` - Suprime incompatibilidades esperadas
- `rendering-activity` - Usa componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Usa ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiere useTransition para estado de carga
- `rendering-resource-hints` - Usa resource hints de React DOM para pre-carga
- `rendering-script-defer-async` - Usa defer o async en etiquetas script

### 7. Rendimiento JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupa cambios CSS mediante clases o cssText
- `js-index-maps` - Construye Map para búsquedas repetidas
- `js-cache-property-access` - Almacena en caché propiedades de objetos en bucles
- `js-cache-function-results` - Almacena en caché resultados de funciones en Map a nivel de módulo
- `js-cache-storage` - Almacena en caché lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combina múltiples filter/map en un bucle
- `js-length-check-first` - Verifica longitud del array antes de comparación costosa
- `js-early-exit` - Retorna temprano de funciones
- `js-hoist-regexp` - Eleva creación de RegExp fuera de bucles
- `js-min-max-loop` - Usa bucle para min/max en lugar de sort
- `js-set-map-lookups` - Usa Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Usa toSorted() para inmutabilidad
- `js-flatmap-filter` - Usa flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferente trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No coloques resultados de `useEffectEvent` en deps de efectos
- `advanced-event-handler-refs` - Almacena controladores de evento en refs
- `advanced-init-once` - Inicializa app una vez por carga de app
- `advanced-use-latest` - useLatest para devoluciones de llamada de ref estables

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

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
