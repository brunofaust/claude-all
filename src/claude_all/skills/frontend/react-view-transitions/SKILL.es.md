---
name: vercel-react-view-transitions
description: "Úselo al añadir transiciones de página, animaciones de cambio de ruta o de elemento compartido en React/Next.js con la View Transition API (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de vista en React

Anime entre estados de la interfaz usando el `document.startViewTransition` nativo del navegador. Declare *qué* con `<ViewTransition>`, dispare *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controle *cómo* con clases CSS. Los navegadores sin soporte omiten las animaciones con elegancia.

## Cuándo animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puede articular qué comunica, no lo añada.

Implemente **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Qué comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartido** (`name`) | "Lo mismo — yendo más profundo" |
| 2 | **Revelado por Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (`key` por elemento) | "Los mismos elementos, nueva disposición" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/desapareció" |
| 5 | **Cambio de ruta** (a nivel de layout) | "Ir a un lugar nuevo" |

Este es un orden de implementación, no una lista de "elija uno". Implemente cada patrón que encaje en la aplicación. Omita un patrón solo si la aplicación no tiene caso de uso para él.

### Elegir el estilo de animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` indexado por tipo | Comunica profundidad espacial |
| Navegación lateral (de pestaña a pestaña) | `<ViewTransition>` simple (fade) o `default="none"` | Sin profundidad que comunicar |
| Revelado por Suspense | props de cadena `enter`/`exit` | Contenido que llega |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — sin animación necesaria |

Reserve los deslizamientos direccionales para la navegación jerárquica (lista → detalle) y las secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para las secuencias ordenadas, la dirección comunica la posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/no ordenada (de pestaña a pestaña) no debe usar deslizamientos direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No instale `react@canary` — el App Router ya incluye React canary internamente. `ViewTransition` funciona directamente. `npm ls react` puede mostrar una versión con aspecto estable; esto es esperado.
- **Sin Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Compatibilidad de navegadores: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores sin soporte.

---

## Flujo de implementación

Al añadir transiciones de vista a una aplicación existente, **siga `references/implementation.md` paso a paso.** Comience por la auditoría — no la omita. Copie las recetas CSS de `references/css-recipes.md` a la hoja de estilos global — no escriba su propio CSS de animación.

---

## Conceptos centrales

### El componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` entre bastidores. Nunca llame a `startViewTransition` usted mismo.

### Desencadenantes de animación

| Desencadenante | Cuándo se dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` insertado por primera vez durante una Transition |
| **exit** | `<ViewTransition>` eliminado por primera vez durante una Transition |
| **update** | Mutaciones del DOM dentro de un `<ViewTransition>`. Con VTs anidadas, la mutación se aplica a la más interna |
| **share** | La VT con nombre se desmonta y otra con el mismo `name` se monta en la misma Transition |

Solo `startTransition`, `useDeferredValue` o `Suspense` activan las VTs. El `setState` común no anima.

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

## Estilos con clases de View Transition

### Props

Valores: `"auto"` (cross-fade del navegador), `"none"` (desactivado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los desencadenantes están desactivados salvo que se enumeren explícitamente.

### Pseudoelementos CSS

- `::view-transition-old(.class)` — instantánea saliente
- `::view-transition-new(.class)` — instantánea entrante
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par antiguo + nuevo

Consulte `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de transición

Etiquete las transiciones con `addTransitionType` para que las VTs puedan elegir animaciones diferentes según el contexto. Llámelo varias veces para apilar tipos — distintas VTs en el árbol reaccionan a tipos distintos:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pase un objeto para mapear tipos a clases CSS. Funciona en `enter`, `exit`, **y** `share`:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, aparición con fade pero salida deslizante direccional:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con varias páginas, extraiga la VT indexada por tipo a un envoltorio reutilizable:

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

`router.back()` y los botones atrás/adelante del navegador **no** desencadenan transiciones de vista (`popstate` es síncrono, incompatible con `startViewTransition`). Use `router.push()` con una URL explícita.

### Tipos y Suspense

Los tipos están disponibles durante la navegación, pero **no** durante revelados posteriores de Suspense (transiciones separadas, sin tipo). Use mapas de tipo para el enter/exit a nivel de página; use props de cadena simples para los revelados de Suspense.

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

- Solo una VT con un `name` dado puede estar montada a la vez — use nombres únicos (`photo-${id}`). Tenga cuidado con los componentes reutilizables: si un componente con una VT con nombre se renderiza tanto en un modal/popover *como* en una página, ambos se montan simultáneamente y rompen el morph. Haga el nombre condicional (mediante una prop) o mueva la VT con nombre fuera del componente compartido al consumidor específico.
- `share` prevalece sobre `enter`/`exit`. Piense cada ruta de navegación: cuando no se forma un par coincidente (por ejemplo, la página de destino no tiene el mismo nombre), se dispara `enter`/`exit` en su lugar. Considere si el elemento necesita una animación de respaldo para esas rutas.
- Nunca use una salida con fade en páginas con morphs compartidos — use un deslizamiento direccional.

---

## Patrones comunes

### Enter/Exit

```jsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

### Reordenación de lista

```jsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

Dispare dentro de `startTransition`. Evite envoltorios `<div>` entre la lista y la VT.

### Composición de elementos compartidos con identidad de lista

Los elementos compartidos y la identidad de lista son preocupaciones independientes — no confunda uno con otro. Cuando un elemento de lista contiene un elemento compartido (por ejemplo, una imagen que se transforma en una vista de detalle), use dos límites `<ViewTransition>` anidados:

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

La VT externa gestiona la reordenación y las animaciones de entrada de la lista. La VT interna gestiona el morph del elemento compartido entre rutas. Si falta cualquiera de las capas, esa animación simplemente no ocurre.

### Forzar reentrada con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Advertencia:** Si envuelve un `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Respaldo de Suspense al contenido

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

Para más patrones, consulte `references/patterns.md`.

---

## Cómo interactúan múltiples VTs

Cada VT que coincide con el desencadenante se dispara simultáneamente en un único `document.startViewTransition`. Las VTs en transiciones **diferentes** (navegación frente a resolución posterior de Suspense) no compiten.

### Use `default="none"` con liberalidad

Sin él, cada VT dispara el cross-fade del navegador en **cada** transición — resoluciones de Suspense, actualizaciones de `useDeferredValue`, revalidaciones en segundo plano. Siempre use `default="none"` y active explícitamente solo los desencadenantes deseados.

### Dos patrones coexisten

**Patrón A — Deslizamientos direccionales:** VT indexada por tipo en cada página, se dispara durante la navegación.
**Patrón B — Revelados por Suspense:** props de cadena simples, se dispara cuando los datos cargan (sin tipo).

Coexisten porque se disparan en momentos distintos. `default="none"` en ambos evita interferencias cruzadas. Siempre empareje `enter` con `exit`. Coloque las VTs direccionales en componentes de página, no en layouts.

### Limitación de VT anidadas

Cuando una VT padre sale, las VTs anidadas dentro de ella **no** disparan su propio enter/exit — solo se anima la VT más externa. Las animaciones escalonadas por elemento durante la navegación de página no son posibles hoy. Consulte [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (indicador `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones del App Router, Server Components), consulte `references/nextjs.md`.

---

## Accesibilidad

Siempre añada el CSS de movimiento reducido de `references/css-recipes.md` a su hoja de estilos global.

---

## Archivos de referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, tiempos de animación, API de eventos, resolución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones de Next.js App Router y detalles de Server Component.

## Documento completo compilado

Para obtener la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
