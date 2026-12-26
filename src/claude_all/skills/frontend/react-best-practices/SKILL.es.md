---
name: vercel-react-best-practices
description: "Directrices de rendimiento de React y Next.js de Vercel. Usa al escribir, revisar o refactorizar código React/Next.js para renderizado, obtención de datos o tamaño del paquete."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Prácticas Recomendadas de React de Vercel

Guía completa de optimización de rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo Aplicar

Consulte estas directrices cuando:
- Escriba nuevos componentes de React o páginas de Next.js
- Implemente obtención de datos (del lado del cliente o del servidor)
- Revise el código en busca de problemas de rendimiento
- Refactorice el código de React/Next.js existente
- Optimice el tamaño del paquete o los tiempos de carga

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminando Cascadas | CRÍTICO | `async-` |
| 2 | Optimización de Tamaño del Paquete | CRÍTICO | `bundle-` |
| 3 | Rendimiento del Lado del Servidor | ALTO | `server-` |
| 4 | Obtención de Datos del Lado del Cliente | MEDIO-ALTO | `client-` |
| 5 | Optimización de Nueva Renderización | MEDIO | `rerender-` |
| 6 | Rendimiento de Renderización | MEDIO | `rendering-` |
| 7 | Rendimiento de JavaScript | BAJO-MEDIO | `js-` |
| 8 | Patrones Avanzados | BAJO | `advanced-` |

## Referencia Rápida

### 1. Eliminando Cascadas (CRÍTICO)

- `async-cheap-condition-before-await` - Verifique condiciones síncronas baratas antes de esperar valores o banderas remotos
- `async-defer-await` - Mueva el await a las ramas donde realmente se use
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie promesas temprano, espere tarde en rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización de Tamaño del Paquete (CRÍTICO)

- `bundle-barrel-imports` - Importe directamente, evite archivos barrel
- `bundle-analyzable-paths` - Prefiera rutas de importación y de sistema de archivos estáticamente analizables para evitar paquetes amplios y traces
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue análisis/logging después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando la función esté activada
- `bundle-preload` - Pre-cargue al pasar el mouse/foco para velocidad percibida

### 3. Rendimiento del Lado del Servidor (ALTO)

- `server-auth-actions` - Autentique acciones de servidor como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite serialización duplicada en props RSC
- `server-hoist-static-io` - Eleve I/O estático (fuentes, logotipos) a nivel de módulo
- `server-no-shared-module-state` - Evite estado de solicitud mutable a nivel de módulo en RSC/SSR
- `server-serialization` - Minimice los datos pasados a componentes de cliente
- `server-parallel-fetching` - Estructure componentes para paralelizar obtenciones
- `server-parallel-nested-fetching` - Encadene obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de Datos del Lado del Cliente (MEDIO-ALTO)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplicadores de oyentes de eventos globales
- `client-passive-event-listeners` - Use oyentes pasivos para desplazamiento
- `client-localstorage-schema` - Versione y minimice datos del localStorage

### 5. Optimización de Nueva Renderización (MEDIO)

- `rerender-defer-reads` - No se suscriba a estado usado solo en devoluciones de llamada
- `rerender-memo` - Extraiga trabajo costoso en componentes memorizados
- `rerender-memo-with-default-value` - Eleve prop predeterminada no primitiva
- `rerender-dependencies` - Use dependencias primitivas en efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Derive estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Use setState funcional para devoluciones de llamada estables
- `rerender-lazy-state-init` - Pase función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida ganchos con dependencias independientes
- `rerender-move-effect-to-event` - Ponga lógica de interacción en controladores de eventos
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Diferencie renderizaciones costosas para mantener la entrada responsiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de Renderización (MEDIO)

- `rendering-animate-svg-wrapper` - Anime el envoltorio div, no el elemento SVG
- `rendering-content-visibility` - Use content-visibilidad para listas largas
- `rendering-hoist-jsx` - Extraiga JSX estático fuera de componentes
- `rendering-svg-precision` - Reduzca precisión de coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo del cliente
- `rendering-hydration-suppress-warning` - Suprima incompatibilidades esperadas
- `rendering-activity` - Use componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para estado de carga
- `rendering-resource-hints` - Use sugerencias de recursos de React DOM para precarga
- `rendering-script-defer-async` - Use defer o async en etiquetas de script

### 7. Rendimiento de JavaScript (BAJO-MEDIO)

- `js-batch-dom-css` - Agrupe cambios de CSS mediante clases o cssText
- `js-index-maps` - Construya Map para búsquedas repetidas
- `js-cache-property-access` - Almacene en caché propiedades de objetos en bucles
- `js-cache-function-results` - Almacene en caché resultados de funciones en Map a nivel de módulo
- `js-cache-storage` - Almacene en caché lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un solo bucle
- `js-length-check-first` - Verifique la longitud del arreglo antes de comparación costosa
- `js-early-exit` - Retorne temprano de funciones
- `js-hoist-regexp` - Eleve creación de RegExp fuera de bucles
- `js-min-max-loop` - Use bucle para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en una pasada
- `js-request-idle-callback` - Diferencie trabajo no crítico al tiempo de inactividad del navegador

### 8. Patrones Avanzados (BAJO)

- `advanced-effect-event-deps` - No ponga resultados de `useEffectEvent` en dependencias de efecto
- `advanced-event-handler-refs` - Guarde controladores de eventos en refs
- `advanced-init-once` - Inicialice la aplicación una vez por carga de aplicación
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
