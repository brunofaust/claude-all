---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Úselo al escribir, revisar o refactorizar código React/Next.js para renderizado, obtención de datos o tamaño del paquete."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores Prácticas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo Aplicar

Consulte estas directrices cuando:
- Escribir nuevos componentes React o páginas Next.js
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
| 5 | Optimización de Re-renderizado | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderizado | MEDIO | `rendering-` |
| 7 | Rendimiento JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condiciones síncronas baratas antes de esperar valores remotos o indicadores
- `async-defer-await` - Mueva el await a las ramas donde se usa realmente
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promesas temprano, espere tarde en rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importe directamente, evite archivos de barril
- `bundle-analyzable-paths` - Prefiera rutas de importación y de sistema de archivos estáticamente analizables para evitar paquetes amplios y traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue análisis/registro después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando la característica se active
- `bundle-preload` - Precargue en hover/enfoque para velocidad percibida

### 3. Rendimiento del Lado del Servidor (ALTO)

- `server-auth-actions` - Autentique acciones de servidor como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite serialización duplicada en props RSC
- `server-hoist-static-io` - Eleve I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado mutante de solicitud a nivel de módulo en RSC/SSR
- `server-serialization` - Minimice datos pasados a componentes de cliente
- `server-parallel-fetching` - Estructure componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadene obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplique oyentes de eventos globales
- `client-passive-event-listeners` - Use oyentes pasivos para desplazamiento
- `client-localstorage-schema` - Versione y minimice datos de localStorage

### 5. Optimización de Re-renderizado (MEDIO)

- `rerender-defer-reads` - No se suscriba a estado solo usado en devoluciones de llamada
- `rerender-memo` - Extraiga trabajo caro en componentes memorizados
- `rerender-memo-with-default-value` - Eleve propuestas no primitivas predeterminadas
- `rerender-dependencies` - Use dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores sin procesar
- `rerender-derived-state-no-effect` - Derive estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Use setState funcional para devoluciones de llamada estables
- `rerender-lazy-state-init` - Pase función a useState para valores caros
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida ganchos con dependencias independientes
- `rerender-move-effect-to-event` - Ponga lógica de interacción en controladores de eventos
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferé renderizaciones costosas para mantener la entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderizado (MEDIO)

- `rendering-animate-svg-wrapper` - Anime el envoltorio div, no el elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca la precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo de cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de carga
- `rendering-resource-hints` - Use sugerencias de recursos de React DOM para precarga
- `rendering-script-defer-async` - Use defer o async en etiquetas de script

### 7. Rendimiento JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupe cambios CSS mediante clases o cssText
- `js-index-maps` - Crea Map para búsquedas repetidas
- `js-cache-property-access` - Almacene en caché propiedades de objetos en bucles
- `js-cache-function-results` - Almacene en caché resultados de funciones en Map a nivel de módulo
- `js-cache-storage` - Almacene en caché lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un ciclo
- `js-length-check-first` - Verifique la longitud del array antes de comparación costosa
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp` - Eleve creación de RegExp fuera de bucles
- `js-min-max-loop` - Use ciclo para min/max en lugar de ordenar
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferá trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No ponga resultados de `useEffectEvent` en dependencias de efecto
- `advanced-event-handler-refs` - Almacene controladores de eventos en refs
- `advanced-init-once` - Inicialice app una vez por carga de app
- `advanced-use-latest` - useLatest para devoluciones de llamada de ref estables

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

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
