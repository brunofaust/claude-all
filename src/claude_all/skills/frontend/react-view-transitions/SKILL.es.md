---
name: vercel-react-view-transitions
description: "Úsalo al agregar transiciones de página, animaciones de cambio de ruta o de elemento compartido en React/Next.js con la View Transition API (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de vista en React

Anima entre estados de la interfaz usando el `document.startViewTransition` nativo del navegador. Declara *qué* con `<ViewTransition>`, activa *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controla *cómo* con clases CSS. Los navegadores sin soporte omiten las animaciones con elegancia.

## Cuándo animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puedes articular qué comunica, no lo agregues.

Implementa **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Qué comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartido** (`name`) | "Lo mismo — yendo más adentro" |
| 2 | **Revelado con Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (`key` por elemento) | "Los mismos elementos, nueva disposición" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/desapareció" |
| 5 | **Cambio de ruta** (a nivel de layout) | "Yendo a un lugar nuevo" |

Este es un orden de implementación, no una lista de "elige uno". Implementa cada patrón que encaje en la app. Omite un patrón solo si la app no tiene caso de uso para él.

### Elegir el estilo de animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` por tipo | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | `<ViewTransition>` simple (fade) o `default="none"` | Sin profundidad que comunicar |
| Revelado con Suspense | props string `enter`/`exit` | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — no hace falta animación |

Reserva los deslizamientos direccionales para la navegación jerárquica (lista → detalle) y las secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica la posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/no ordenada (pestaña a pestaña) no debe usar deslizamientos direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No instales `react@canary` — el App Router ya incluye React canary internamente. `ViewTransition` funciona de entrada. `npm ls react` puede mostrar una versión con aspecto estable; esto es esperado.
- **Sin Next.js:** Instala `react@canary react-dom@canary` (`ViewTransition` no está en el React estable).
- Soporte del navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores sin soporte.

---

## Flujo de implementación

Al agregar transiciones de vista a una app existente, **sigue `references/implementation.md` paso a paso.** Empieza por la auditoría — no la omitas. Copia las recetas CSS de `references/css-recipes.md` a la hoja de estilos global — no escribas tu propio CSS de animación.

---

## Conceptos centrales

### El componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` entre bastidores. Nunca llames tú mismo a `startViewTransition`.

### Disparadores de animación

| Disparador | Cuándo se activa |
|---------|--------------|
| **enter** | `<ViewTransition>` insertado por primera vez durante una Transition |
| **exit** | `<ViewTransition>` eliminado por primera vez durante una Transition |
| **update** | Mutaciones del DOM dentro de un `<ViewTransition>`. Con VTs anidadas, la mutación se aplica a la más interna |
| **share** | Una VT con nombre se desmonta y otra con el mismo `name` se monta en la misma Transition |

Solo `startTransition`, `useDeferredValue` o `Suspense` activan las VTs. Un `setState` común no anima.

### Regla crítica de ubicación

`<ViewTransition>` solo activa enter/exit si aparece **antes que cualquier nodo del DOM**:

```jsx
// Works
<ViewTransition enter="auto" exit="auto">
  <div>Content</div>
</ViewTransition>

// Broken — div wraps the VT, suppressing enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Content</div>
  </ViewTransition>
</div>
```

---

## Estilizar con clases de View Transition

### Props

Valores: `"auto"` (cross-fade del navegador), `"none"` (desactivado), `"class-name"` (CSS personalizado) o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los disparadores están desactivados salvo que se enumeren explícitamente.

### Pseudoelementos CSS

- `::view-transition-old(.class)` — instantánea saliente
- `::view-transition-new(.class)` — instantánea entrante
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par antiguo + nuevo

Consulta `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de transición

Etiqueta las transiciones con `addTransitionType` para que las VTs puedan elegir animaciones distintas según el contexto. Llámalo varias veces para acumular tipos — distintas VTs en el árbol reaccionan a tipos distintos:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pasa un objeto para mapear tipos a clases CSS. Funciona en `enter`, `exit` **y** `share`:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, fade de entrada pero deslizamiento direccional de salida:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para apps con varias páginas, extrae la VT por tipo a un wrapper reutilizable:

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

### `router.back()` y el botón atrás del navegador

`router.back()` y los botones atrás/adelante del navegador **no** activan transiciones de vista (`popstate` es síncrono, incompatible con `startViewTransition`). Usa `router.push()` con una URL explícita.

### Tipos y Suspense

Los tipos están disponibles durante la navegación, pero **no** durante revelados posteriores con Suspense (transiciones separadas, sin tipo). Usa mapas de tipos para enter/exit a nivel de página; usa props string simples para revelados con Suspense.

---

## Transiciones de elemento compartido

El mismo `name` en dos VTs — una desmontándose, otra montándose — crea un morph de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// On the other view — same name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo una VT con un `name` dado puede estar montada a la vez — usa nombres únicos (`photo-${id}`). Ten cuidado con los componentes reutilizables: si un componente con una VT con nombre se renderiza tanto en un modal/popover *como* en una página, ambos se montan simultáneamente y rompen el morph. O haz el nombre condicional (mediante una prop) o mueve la VT con nombre fuera del componente compartido, al consumidor específico.
- `share` tiene precedencia sobre `enter`/`exit`. Piensa cada ruta de navegación: cuando no se forma ningún par coincidente (p. ej., la página destino no tiene el mismo nombre), se activa `enter`/`exit` en su lugar. Considera si el elemento necesita una animación de reserva para esas rutas.
- Nunca uses una salida con fade-out en páginas con morphs compartidos — usa un deslizamiento direccional en su lugar.

---

## Patrones comunes

### Enter/Exit

```jsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

### Reordenar lista

```jsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

Activa dentro de `startTransition`. Evita wrappers `<div>` entre la lista y la VT.

### Componer elementos compartidos con identidad de lista

Los elementos compartidos y la identidad de lista son preocupaciones independientes — no confundas una con otra. Cuando un elemento de lista contiene un elemento compartido (p. ej., una imagen que se transforma en una vista de detalle), usa dos límites `<ViewTransition>` anidados:

```jsx
{items.map(item => (
  <ViewTransition key={item.id}>                                      {/* list identity */}
    <Link href={`/items/${item.id}`}>
      <ViewTransition name={`item-image-${item.id}`} share="morph">   {/* shared element */}
        <Image src={item.image} />
      </ViewTransition>
      <p>{item.name}</p>
    </Link>
  </ViewTransition>
))}
```

La VT externa maneja las animaciones de reordenación/enter de la lista. La VT interna maneja el morph de elemento compartido entre rutas. Si falta cualquiera de las capas, esa animación simplemente no ocurre.

### Forzar reentrada con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Precaución:** Si envuelves un `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener los datos.

### Fallback de Suspense al contenido

Cross-fade simple:
```jsx
<ViewTransition>
  <Suspense fallback={<Skeleton />}><Content /></Suspense>
</ViewTransition>
```

Revelado direccional:
```jsx
<Suspense fallback={<ViewTransition exit="slide-down"><Skeleton /></ViewTransition>}>
  <ViewTransition enter="slide-up" default="none"><Content /></ViewTransition>
</Suspense>
```

Para más patrones, consulta `references/patterns.md`.

---

## Cómo interactúan varias VTs

Cada VT que coincide con el disparador se activa simultáneamente en un único `document.startViewTransition`. Las VTs en transiciones **distintas** (navegación frente a resolución posterior de Suspense) no compiten.

### Usa `default="none"` con liberalidad

Sin eso, cada VT activa el cross-fade del navegador en **cada** transición — resoluciones de Suspense, actualizaciones de `useDeferredValue`, revalidaciones en segundo plano. Usa siempre `default="none"` y activa explícitamente solo los disparadores deseados.

### Dos patrones coexisten

**Patrón A — Deslizamientos direccionales:** VT por tipo en cada página, se activa durante la navegación.
**Patrón B — Revelados con Suspense:** Props string simples, se activa cuando cargan los datos (sin tipo).

Coexisten porque se activan en momentos distintos. `default="none"` en ambos evita interferencias cruzadas. Combina siempre `enter` con `exit`. Ubica las VTs direccionales en los componentes de página, no en los layouts.

### Limitación de VT anidada

Cuando una VT padre sale, las VTs anidadas dentro de ella **no** activan su propio enter/exit — solo se anima la VT más externa. Las animaciones escalonadas por elemento durante la navegación de página no son posibles hoy. Consulta [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (flag `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones del App Router, Server Components), consulta `references/nextjs.md`.

---

## Accesibilidad

Agrega siempre el CSS de movimiento reducido de `references/css-recipes.md` a tu hoja de estilos global.

---

## Archivos de referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, tiempos de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones del Next.js App Router y detalles de Server Component.

## Documento completo compilado

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
