---
name: vercel-react-best-practices
description: "Pautas de rendimiento de React y Next.js de Vercel. Úsalas al escribir, revisar o refactorizar código React/Next.js en cuanto a renderizado, obtención de datos o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Mejores prácticas de React de Vercel

Guía integral de optimización del rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo aplicar

Consulta estas pautas cuando:
- Escribas nuevos componentes React o páginas Next.js
- Implementes obtención de datos (en el cliente o en el servidor)
- Revises código en busca de problemas de rendimiento
- Refactorices código React/Next.js existente
- Optimices el tamaño del bundle o los tiempos de carga

## Categorías de reglas por prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminación de waterfalls | CRITICAL | `async-` |
| 2 | Optimización del tamaño del bundle | CRITICAL | `bundle-` |
| 3 | Rendimiento en el servidor | HIGH | `server-` |
| 4 | Obtención de datos en el cliente | MEDIUM-HIGH | `client-` |
| 5 | Optimización de re-renderizado | MEDIUM | `rerender-` |
| 6 | Rendimiento de renderizado | MEDIUM | `rendering-` |
| 7 | Rendimiento en JavaScript | LOW-MEDIUM | `js-` |
| 8 | Patrones avanzados | LOW | `advanced-` |

## Referencia rápida

### 1. Eliminación de waterfalls (CRITICAL)

- `async-cheap-condition-before-await` - Verifica condiciones síncronas baratas antes de esperar flags o valores remotos
- `async-defer-await` - Mueve el await a las ramas donde realmente se usa
- `async-parallel` - Usa Promise.all() para operaciones independientes
- `async-dependencies` - Usa better-all para dependencias parciales
- `async-api-routes` - Inicia las promesas temprano, espera tarde en las rutas de API
- `async-suspense-boundaries` - Usa Suspense para transmitir contenido

### 2. Optimización del tamaño del bundle (CRITICAL)

- `bundle-barrel-imports` - Importa directamente, evita los barrel files
- `bundle-analyzable-paths` - Prefiere rutas de importación y del sistema de archivos analizables estáticamente para evitar bundles y traces amplios
- `bundle-dynamic-imports` - Usa next/dynamic para componentes pesados
- `bundle-defer-third-party` - Carga analytics/logging después de la hidratación
- `bundle-conditional` - Carga módulos solo cuando se activa la función
- `bundle-preload` - Precarga al pasar el cursor o enfocar para mayor velocidad percibida

### 3. Rendimiento en el servidor (HIGH)

- `server-auth-actions` - Autentica las server actions como las rutas de API
- `server-cache-react` - Usa React.cache() para deduplicación por solicitud
- `server-cache-lru` - Usa caché LRU para caché entre solicitudes
- `server-dedup-props` - Evita la serialización duplicada en las props de RSC
- `server-hoist-static-io` - Eleva la E/S estática (fuentes, logos) al nivel del módulo
- `server-no-shared-module-state` - Evita estado mutable a nivel de módulo por solicitud en RSC/SSR
- `server-serialization` - Minimiza los datos pasados a los componentes del cliente
- `server-parallel-fetching` - Reestructura los componentes para paralelizar las obtenciones
- `server-parallel-nested-fetching` - Encadena obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Usa after() para operaciones no bloqueantes

### 4. Obtención de datos en el cliente (MEDIUM-HIGH)

- `client-swr-dedup` - Usa SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplica los listeners globales de eventos
- `client-passive-event-listeners` - Usa listeners pasivos para el desplazamiento
- `client-localstorage-schema` - Versiona y minimiza los datos de localStorage

### 5. Optimización de re-renderizado (MEDIUM)

- `rerender-defer-reads` - No te suscribas a estado usado solo en callbacks
- `rerender-memo` - Extrae el trabajo costoso a componentes memorizados
- `rerender-memo-with-default-value` - Eleva las props por defecto no primitivas
- `rerender-dependencies` - Usa dependencias primitivas en los effects
- `rerender-derived-state` - Suscríbete a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Deriva el estado durante el render, no en los effects
- `rerender-functional-setstate` - Usa setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pasa una función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evita memo para primitivos simples
- `rerender-split-combined-hooks` - Divide hooks con dependencias independientes
- `rerender-move-effect-to-event` - Pon la lógica de interacción en los handlers de eventos
- `rerender-transitions` - Usa startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Difiere los renders costosos para mantener la entrada receptiva
- `rerender-use-ref-transient-values` - Usa refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No definas componentes dentro de componentes

### 6. Rendimiento de renderizado (MEDIUM)

- `rendering-animate-svg-wrapper` - Anima el wrapper div, no el elemento SVG
- `rendering-content-visibility` - Usa content-visibility para listas largas
- `rendering-hoist-jsx` - Extrae el JSX estático fuera de los componentes
- `rendering-svg-precision` - Reduce la precisión de las coordenadas SVG
- `rendering-hydration-no-flicker` - Usa un script en línea para datos solo del cliente
- `rendering-hydration-suppress-warning` - Suprime las diferencias esperadas
- `rendering-activity` - Usa el componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Usa ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiere useTransition para el estado de carga
- `rendering-resource-hints` - Usa los resource hints de React DOM para la precarga
- `rendering-script-defer-async` - Usa defer o async en las etiquetas script

### 7. Rendimiento en JavaScript (LOW-MEDIUM)

- `js-batch-dom-css` - Agrupa los cambios de CSS mediante clases o cssText
- `js-index-maps` - Construye un Map para búsquedas repetidas
- `js-cache-property-access` - Cachea el acceso a propiedades en bucles
- `js-cache-function-results` - Cachea los resultados de funciones en un Map a nivel de módulo
- `js-cache-storage` - Cachea las lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combina varios filter/map en un solo bucle
- `js-length-check-first` - Verifica la longitud del array antes de la comparación costosa
- `js-early-exit` - Retorna temprano desde las funciones
- `js-hoist-regexp` - Eleva la creación de RegExp fuera de los bucles
- `js-min-max-loop` - Usa bucle para min/max en lugar de sort
- `js-set-map-lookups` - Usa Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Usa toSorted() para inmutabilidad
- `js-flatmap-filter` - Usa flatMap para mapear y filtrar en una sola pasada
- `js-request-idle-callback` - Difiere el trabajo no crítico al tiempo ocioso del navegador

### 8. Patrones avanzados (LOW)

- `advanced-effect-event-deps` - No pongas los resultados de `useEffectEvent` en las dependencias del effect
- `advanced-event-handler-refs` - Guarda los handlers de eventos en refs
- `advanced-init-once` - Inicializa la app una vez por carga de la app
- `advanced-use-latest` - useLatest para refs de callbacks estables

## Cómo usar

Lee los archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

```
rules/async-parallel.md
rules/bundle-barrel-imports.md
```

Cada archivo de reglas contiene:
- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento completo compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
