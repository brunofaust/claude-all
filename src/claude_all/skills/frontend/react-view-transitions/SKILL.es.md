---
name: vercel-react-view-transitions
description: "Usar al agregar transiciones de página, animaciones de cambio de ruta o elementos compartidos en React/Next.js con la View Transition API (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de Vista React

Anime entre estados de UI usando el `document.startViewTransition` nativo del browser. Declare *qué* con `<ViewTransition>`, dispare *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controle *cómo* con clases CSS. Browsers sin soporte omiten animaciones graciosamente.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puede articular qué comunica, no la agregue.

Implemente **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Qué comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartido** (`name`) | "Misma cosa — yendo más profundo" |
| 2 | **Revelación Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (per-item `key`) | "Mismos items, nuevo arreglo" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/desapareció" |
| 5 | **Cambio de ruta** (nivel layout) | "Yendo a un nuevo lugar" |

Este es un orden de implementación, no una lista "elija uno". Implemente cada patrón que encaje en la app. Omita un patrón solo si la app no tiene caso de uso para él.

### Elegir Estilo de Animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | Type-keyed `nav-forward` / `nav-back` | Comunica profundidad espacial |
| Navegación lateral (tab-a-tab) | `<ViewTransition>` bare (fade) o `default="none"` | Sin profundidad para comunicar |
| Revelación Suspense | `enter`/`exit` string props | Contenido llegando |
| Revalidación / refresh en background | `default="none"` | Silencioso — sin animación necesaria |

Reserve slides direccionales para navegación jerárquica (lista → detalle) y secuencias ordenadas (prev/next foto, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica posición: "next" desliza desde la derecha, "previous" desde la izquierda. Navegación lateral/no-ordenada (tab-a-tab) no debe usar slides direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** **No** instale `react@canary` — el App Router ya empaqueta React canary internamente. `ViewTransition` funciona out of the box. `npm ls react` puede mostrar versión estable; esto es esperado.
- **Sin Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` no está en React stable).
- Soporte del browser: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación graciosa en browsers sin soporte.

---

## Flujo de Implementación

Al agregar view transitions a una app existente, **siga `references/implementation.md` paso a paso.** Comience con la auditoría — no la omita. Copie las recetas CSS de `references/css-recipes.md` al stylesheet global — no escriba su propio CSS de animación.

---

## Conceptos Fundamentales

### El Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React auto-asigna un `view-transition-name` único y llama `document.startViewTransition` entre bastidores. Nunca llame `startViewTransition` usted mismo.

### Disparadores de Animación

| Disparador | Cuándo dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` primer insertado durante una Transition |
| **exit** | `<ViewTransition>` primer removido durante una Transition |
| **update** | Mutações DOM dentro de un `<ViewTransition>`. Con VTs anidadas, mutación aplica a la más interna |
| **share** | VT nombrada desmonta y otra con mismo `name` monta en la misma Transition |

Solo `startTransition`, `useDeferredValue`, o `Suspense` activan VTs. `setState` regular no anima.

### Regla Crítica de Posicionamiento

`<ViewTransition>` solo activa enter/exit si aparece **antes de cualquier nodo DOM**:

```jsx
// Funciona
<ViewTransition enter="auto" exit="auto">
  <div>Contenido</div>
</ViewTransition>

// Roto — div envuelve el VT, suprimiendo enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Contenido</div>
  </ViewTransition>
</div>
```

---

## Estilizado con Clases de View Transition

### Props

Valores: `"auto"` (cross-fade del browser), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones type-specific.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los disparadores están off a menos que listados explícitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de salida
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par old + new

Vea `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Etiquete transitions con `addTransitionType` para que VTs puedan elegir animaciones diferentes basadas en contexto. Llame múltiples veces para apilar types — VTs diferentes en el árbol reaccionan a types diferentes:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pase un objeto para mapear types a clases CSS. Funciona en `enter`, `exit`, **y** `share`:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'slide-from-right', 'nav-back': 'slide-from-left', default: 'none' }}
  exit={{ 'nav-forward': 'slide-to-left', 'nav-back': 'slide-to-right', default: 'none' }}
  share={{ 'nav-forward': 'morph-forward', 'nav-back': 'morph-back', default: 'morph' }}
  default="none"
>
  <Page />
</ViewTransition>
```

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, fade in pero slide out direccional:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere clave `default` en el objeto.

Para apps con múltiples páginas, extraiga el VT type-keyed en wrapper reutilizable:

```jsx
export function DirectionalTransition({ children }: { children: React.ReactNode }) {
  return (
    <ViewTransition
      enter={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      default="none"
    >
      {children}
    </ViewTransition>
  );
}
```

### `router.back()` y Botón Atrás del Browser

`router.back()` y los botones atrás/adelante del browser **no** disparan view transitions (`popstate` es síncrono, incompatible con `startViewTransition`). Use `router.push()` con URL explícita en su lugar.

### Tipos y Suspense

Types están disponibles durante navegación pero **no** durante revelaciones Suspense subsecuentes (transiciones separadas, sin type). Use type maps para page-level enter/exit; use string props simples para revelaciones Suspense.

---

## Transiciones de Elemento Compartido

Mismo `name` en dos VTs — una desmontando, una montando — crea morph de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra view — mismo name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo una VT con un dado `name` puede estar montada a la vez — use nombres únicos (`photo-${id}`). Cuidado con componentes reutilizables: si un componente con VT nombrado se renderiza tanto en modal/popover *y* página, ambos montan simultáneamente y rompen el morph. O haga el name condicional (via prop) o mueva la VT nombrada fuera del componente compartido al consumidor específico.
- `share` tiene precedencia sobre `enter`/`exit`. Piense en cada camino de navegación: cuando ningún par correspondiente se forma (ej., página objetivo no tiene mismo name), `enter`/`exit` dispara en su lugar. Considere si el elemento necesita animación fallback para esos caminos.
- Nunca use fade-out exit en páginas con shared morphs — use slide direccional en su lugar.

---

## Patrones Comunes

### Enter/Exit

```jsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

### Reordenamiento de Lista

```jsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

Disparar dentro de `startTransition`. Evite `<div>`s wrapper entre lista y VT.

### Componiendo Elementos Compartidos con Identidad de Lista

Elementos compartidos e identidad de lista son preocupaciones independientes — no confunda una con la otra. Cuando un item de lista contiene un elemento compartido (ej., imagen que morphea a vista de detalle), use dos boundaries `<ViewTransition>` anidados:

```jsx
{items.map(item => (
  <ViewTransition key={item.id}>                                      {/* identidad de lista */}
    <Link href={`/items/${item.id}`}>
      <ViewTransition name={`item-image-${item.id}`} share="morph">   {/* elemento compartido */}
        <Image src={item.image} />
      </ViewTransition>
      <p>{item.name}</p>
    </Link>
  </ViewTransition>
))}
```

El VT externo maneja animaciones de reorden/enter de lista. El VT interno maneja morph cross-route de elemento compartido. Faltar cualquier capa significa que esa animación silenciosamente no ocurre.

### Forzar Re-Enter con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Si envolviendo `<Suspense>`, cambiar `key` remonta el boundary y rehace fetch.

### Suspense Fallback a Contenido

Cross-fade simple:
```jsx
<ViewTransition>
  <Suspense fallback={<Skeleton />}><Content /></Suspense>
</ViewTransition>
```

Revelación direccional:
```jsx
<Suspense fallback={<ViewTransition exit="slide-down"><Skeleton /></ViewTransition>}>
  <ViewTransition enter="slide-up" default="none"><Content /></ViewTransition>
</Suspense>
```

Para más patrones, vea `references/patterns.md`.

---

## Cómo Múltiples VTs Interactúan

Toda VT correspondiente al disparador dispara simultáneamente en un único `document.startViewTransition`. VTs en transiciones **diferentes** (navegación vs posterior Suspense resolve) no compiten.

### Use `default="none"` Liberalmente

Sin él, toda VT dispara el cross-fade del browser en **toda** transición — Suspense resuelve, `useDeferredValue` updates, revalidaciones en background. Siempre use `default="none"` y habilite explícitamente solo disparadores deseados.

### Dos Patrones Coexisten

**Patrón A — Slides direccionales:** VT type-keyed en cada página, dispara durante navegación.
**Patrón B — Revelaciones Suspense:** String props simples, dispara cuando datos cargan (sin type).

Coexisten porque disparan en momentos diferentes. `default="none"` en ambos previene cross-interferencia. Siempre pare `enter` con `exit`. Coloque VTs direccionales en componentes de página, no layouts.

### Limitación de VT Anidada

Cuando un VT padre sale, VTs anidadas dentro de él **no** disparan sus propios enter/exit — solo el VT más externo anima. Animaciones per-item escalonadas durante navegación de página no son posibles hoy. Vea [react#36135](https://github.com/facebook/react/pull/36135) para fix experimental opt-in.

---

## Integración Next.js

Para setup Next.js (`experimental.viewTransition` flag, `transitionTypes` prop en `next/link`, patrones App Router, Server Components), vea `references/nextjs.md`.

---

## Accesibilidad

Siempre agregue el CSS de reduced motion de `references/css-recipes.md` a su stylesheet global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, timing de animación, events API, troubleshooting.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones Next.js App Router y detalles Server Component.

## Documento Compilado Completo

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
