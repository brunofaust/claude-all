---
name: vercel-react-best-practices
description: "Directrices de rendimiento en React y Next.js de Vercel. Úselo al escribir, revisar o refactorizar código React/Next.js en cuanto a renderizado, obtención de datos o tamaño del bundle."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Prácticas recomendadas de Vercel para React

Guía completa de optimización del rendimiento para aplicaciones React y Next.js, mantenida por Vercel. Contiene 70 reglas en 8 categorías, priorizadas por impacto para guiar la refactorización automatizada y la generación de código.

## Cuándo aplicar

Consulte estas directrices cuando:
- Escriba nuevos componentes React o páginas de Next.js
- Implemente la obtención de datos (en el cliente o en el servidor)
- Revise el código en busca de problemas de rendimiento
- Refactorice el código React/Next.js existente
- Optimice el tamaño del bundle o los tiempos de carga

## Categorías de reglas por prioridad

| Prioridad | Categoría | Impacto | Prefijo |
|----------|----------|--------|--------|
| 1 | Eliminación de cascadas | CRITICAL | `async-` |
| 2 | Optimización del tamaño del bundle | CRITICAL | `bundle-` |
| 3 | Rendimiento en el servidor | HIGH | `server-` |
| 4 | Obtención de datos en el cliente | MEDIUM-HIGH | `client-` |
| 5 | Optimización de la nueva renderización | MEDIUM | `rerender-` |
| 6 | Rendimiento de renderizado | MEDIUM | `rendering-` |
| 7 | Rendimiento de JavaScript | LOW-MEDIUM | `js-` |
| 8 | Patrones avanzados | LOW | `advanced-` |

## Referencia rápida

### 1. Eliminación de cascadas (CRITICAL)

- `async-cheap-condition-before-await` - Verifique condiciones síncronas económicas antes de esperar indicadores o valores remotos
- `async-defer-await` - Mueva el await a las ramas donde realmente se utiliza
- `async-parallel` - Use Promise.all() para operaciones independientes
- `async-dependencies` - Use better-all para dependencias parciales
- `async-api-routes` - Inicie las promesas temprano, espere tarde en las rutas de API
- `async-suspense-boundaries` - Use Suspense para transmitir contenido

### 2. Optimización del tamaño del bundle (CRITICAL)

- `bundle-barrel-imports` - Importe directamente, evite archivos barrel
- `bundle-analyzable-paths` - Prefiera rutas de importación y del sistema de archivos analizables estáticamente para evitar bundles y rastreos amplios
- `bundle-dynamic-imports` - Use next/dynamic para componentes pesados
- `bundle-defer-third-party` - Cargue analytics/logging después de la hidratación
- `bundle-conditional` - Cargue módulos solo cuando se active la característica
- `bundle-preload` - Precargue al pasar el cursor o enfocar para velocidad percibida

### 3. Rendimiento en el servidor (HIGH)

- `server-auth-actions` - Autentique las acciones del servidor como rutas de API
- `server-cache-react` - Use React.cache() para deduplicación por solicitud
- `server-cache-lru` - Use caché LRU para caché entre solicitudes
- `server-dedup-props` - Evite la serialización duplicada en props de RSC
- `server-hoist-static-io` - Eleve la E/S estática (fuentes, logotipos) al nivel del módulo
- `server-no-shared-module-state` - Evite el estado mutable de solicitud a nivel de módulo en RSC/SSR
- `server-serialization` - Minimice los datos pasados a componentes del cliente
- `server-parallel-fetching` - Reestructure componentes para paralelizar las obtenciones
- `server-parallel-nested-fetching` - Encadene obtenciones anidadas por elemento en Promise.all
- `server-after-nonblocking` - Use after() para operaciones no bloqueantes

### 4. Obtención de datos en el cliente (MEDIUM-HIGH)

- `client-swr-dedup` - Use SWR para deduplicación automática de solicitudes
- `client-event-listeners` - Deduplique los oyentes globales de eventos
- `client-passive-event-listeners` - Use oyentes pasivos para el desplazamiento
- `client-localstorage-schema` - Versione y minimice los datos de localStorage

### 5. Optimización de la nueva renderización (MEDIUM)

- `rerender-defer-reads` - No se suscriba a estado usado solo en callbacks
- `rerender-memo` - Extraiga el trabajo costoso a componentes memoizados
- `rerender-memo-with-default-value` - Eleve las props predeterminadas no primitivas
- `rerender-dependencies` - Use dependencias primitivas en los efectos
- `rerender-derived-state` - Suscríbase a booleanos derivados, no a valores brutos
- `rerender-derived-state-no-effect` - Derive el estado durante el renderizado, no en efectos
- `rerender-functional-setstate` - Use setState funcional para callbacks estables
- `rerender-lazy-state-init` - Pase una función a useState para valores costosos
- `rerender-simple-expression-in-memo` - Evite memo para primitivos simples
- `rerender-split-combined-hooks` - Divida hooks con dependencias independientes
- `rerender-move-effect-to-event` - Coloque la lógica de interacción en controladores de eventos
- `rerender-transitions` - Use startTransition para actualizaciones no urgentes
- `rerender-use-deferred-value` - Aplace renderizados costosos para mantener la entrada receptiva
- `rerender-use-ref-transient-values` - Use refs para valores transitorios frecuentes
- `rerender-no-inline-components` - No defina componentes dentro de componentes

### 6. Rendimiento de renderizado (MEDIUM)

- `rendering-animate-svg-wrapper` - Anime el contenedor div, no el elemento SVG
- `rendering-content-visibility` - Use content-visibility para listas largas
- `rendering-hoist-jsx` - Extraiga el JSX estático fuera de los componentes
- `rendering-svg-precision` - Reduzca la precisión de las coordenadas SVG
- `rendering-hydration-no-flicker` - Use script en línea para datos solo del cliente
- `rendering-hydration-suppress-warning` - Suprima discrepancias esperadas
- `rendering-activity` - Use el componente Activity para mostrar/ocultar
- `rendering-conditional-render` - Use operador ternario, no && para condicionales
- `rendering-usetransition-loading` - Prefiera useTransition para el estado de carga
- `rendering-resource-hints` - Use indicaciones de recursos de React DOM para la precarga
- `rendering-script-defer-async` - Use defer o async en etiquetas script

### 7. Rendimiento de JavaScript (LOW-MEDIUM)

- `js-batch-dom-css` - Agrupe los cambios de CSS mediante clases o cssText
- `js-index-maps` - Construya un Map para búsquedas repetidas
- `js-cache-property-access` - Cachee el acceso a propiedades en bucles
- `js-cache-function-results` - Cachee los resultados de funciones en un Map a nivel de módulo
- `js-cache-storage` - Cachee las lecturas de localStorage/sessionStorage
- `js-combine-iterations` - Combine múltiples filter/map en un solo bucle
- `js-length-check-first` - Verifique la longitud del array antes de una comparación costosa
- `js-early-exit` - Salga temprano de las funciones
- `js-hoist-regexp` - Eleve la creación de RegExp fuera de los bucles
- `js-min-max-loop` - Use un bucle para min/max en lugar de sort
- `js-set-map-lookups` - Use Set/Map para búsquedas O(1)
- `js-tosorted-immutable` - Use toSorted() para inmutabilidad
- `js-flatmap-filter` - Use flatMap para mapear y filtrar en una sola pasada
- `js-request-idle-callback` - Aplace el trabajo no crítico al tiempo ocioso del navegador

### 8. Patrones avanzados (LOW)

- `advanced-effect-event-deps` - No coloque resultados de `useEffectEvent` en dependencias de efectos
- `advanced-event-handler-refs` - Almacene controladores de eventos en refs
- `advanced-init-once` - Inicialice la aplicación una vez por carga
- `advanced-use-latest` - useLatest para refs de callback estables

## Cómo usar

Lea los archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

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

Para obtener la guía completa con todas las reglas expandidas: `AGENTS.md`
