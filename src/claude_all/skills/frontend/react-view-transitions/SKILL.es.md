---
name: vercel-react-view-transitions
description: >-
  Usar al agregar transiciones de página, animaciones de cambio de ruta o elementos compartidos en React/Next.js con la View Transition API (el componente ViewTransition).
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de Vista de React

Anime entre estados de UI usando el `document.startViewTransition` nativo del navegador. Declara *qué* con `<ViewTransition>`, dispara *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controla *cómo* con clases CSS. Los navegadores sin soporte omiten animaciones de forma elegante.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puedes articular lo que comunica, no lo agregues.

Implementa **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Lo que comunica |
|-----------|--------|-----------------|
| 1 | Elemento compartido (`name`) | "Mismo objeto — profundizando" |
| 2 | Revelación de Suspense | "Datos cargados" |
| 3 | Identidad de lista (`key` por elemento) | "Mismos elementos, nuevo orden" |
| 4 | Cambio de estado (`enter`/`exit`) | "Algo apareció/disparicionó" |
| 5 | Cambio de ruta (nivel de diseño) | "Yendo a un nuevo lugar" |

Este es un orden de implementación, no una lista "elige uno". Implementa cada patrón que encaje en la app. Omite solo un patrón si la app no tiene caso de uso para él.

### Elegir Estilo de Animación

| Contexto | Animación | Por qué |
|----------|-----------|---------|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` con clave de tipo | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | `<ViewTransition>` simple (fade) o `default="none"` | Sin profundidad que comunicar |
| Revelación de Suspense | props de string `enter`/`exit` | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — ninguna animación necesaria |

Reserva diapositivas direccionales para navegación jerárquica (lista → detalle) y secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/desordenada (pestaña a pestaña) no debe usar diapositivas direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No **instales** `react@canary` — el App Router ya agrupa React canary internamente. `ViewTransition` funciona de inmediato. `npm ls react` puede mostrar una versión de aspecto estable; esto es esperado.
- **Sin Next.js:** Instala `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Soporte de navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores no compatibles.

---

## Flujo de Implementación

Al agregar transiciones de vista a una app existente, **sigue `references/implementation.md` paso a paso.** Comienza con la auditoría — no la omitas. Copia las recetas CSS de `references/css-recipes.md` en la hoja de estilos global — no escribas tu propia CSS de animación.

---

## Conceptos Fundamentales

### El Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` entre bastidores. Nunca llames a `startViewTransition` tú mismo.

### Disparadores de Animación

| Disparador | Cuando dispara |
|------------|---------------|
| **enter** | `<ViewTransition>` insertado primero durante una Transición |
| **exit** | `<ViewTransition>` eliminado primero durante una Transición |
| **update** | Mutaciones DOM dentro de un `<ViewTransition>`. Con VTs anidados, la mutación aplica al más interno |
| **share** | VT con nombre se desmonta y otro con el mismo `name` se monta en la misma Transición |

Solo `startTransition`, `useDeferredValue` o `Suspense` activan VTs. `setState` regular no anima.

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

## Estilizando con Clases de Transición de Vista

### Props

Valores: `"auto"` (fade del navegador), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los disparadores están desactivados a menos que se indiquen explícitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de salida
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par antiguo + nuevo

Véase `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Etiqueta transiciones con `addTransitionType` para que los VT elijan animaciones diferentes según el contexto. Llámalo varias veces para apilar tipos — diferentes VTs en el árbol reaccionan a diferentes tipos:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, desvanecer al entrar pero deslizar al salir direccionalmente:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con múltiples páginas, extrae el VT claveado por tipo en un contenedor reutilizable:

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

### `router.back()` y Botón Atrás del Navegador

`router.back()` y los botones atrás/adelante del navegador **no** activan transiciones de vista (`popstate` es síncrono, incompatible con `startViewTransition`). Usa `router.push()` con una URL explícita en su lugar.

### Tipos y Suspense

Los tipos están disponibles durante la navegación pero **no** durante revelaciones posteriores de Suspense (transiciones separadas, sin tipo). Usa mapas de tipo para enter/exit a nivel de página; usa props de cadena simples para revelaciones de Suspense.

---

## Transiciones de Elemento Compartido

Mismo `name` en dos VT — uno desmontándose, otro montándose — crea un morph de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra vista — mismo nombre
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo un VT con un determinado `name` puede estar montado a la vez — usa nombres únicos (`photo-${id}`). Cuidado con componentes reutilizables: si un componente con VT con nombre se renderiza en un modal/popover **y** en una página, ambos montan simultáneamente y rompen el morph. O haz el nombre condicional (vía prop) o mueve el VT con nombre del componente compartido al consumidor específico.
- `share` tiene prioridad sobre `enter`/`exit`. Piensa en cada camino de navegación: cuando ningún par coincidente se forma (por ejemplo, la página de destino no tiene el mismo nombre), `enter`/`exit` se activa en su lugar. Considera si el elemento necesita una animación de respaldo para esos caminos.
- Nunca uses una salida de desvanecimiento en páginas con morphs compartidos — usa un deslizamiento direccional en su lugar.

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

Dispara dentro de `startTransition`. Evita wrappers `<div>` entre lista y VT.

### Componer Elementos Compartidos con Identidad de Lista

Los elementos compartidos y la identidad de lista son preocupaciones independientes — no confundas una con la otra. Cuando un elemento de lista contiene un elemento compartido (por ejemplo, una imagen que hace morph a una vista de detalle), usa dos límites `<ViewTransition>` anidados:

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

El VT externo maneja reordenamiento/animaciones de entrada de lista. El VT interno maneja el morph de elemento compartido entre rutas. Falta cualquiera de las capas significa que esa animación silenciosamente no ocurre.

### Forzar Re-Entrada con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Si envuelves `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Fallback de Suspense a Contenido

Desvanecimiento simple:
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

Para más patrones, ve `references/patterns.md`.

---

## Cómo Interactúan Múltiples VTs

Cada VT que coincide con el disparador se activa simultáneamente en un solo `document.startViewTransition`. Los VT en **transiciones diferentes** (navegación versus resolución posterior de Suspense) no compiten.

### Usa `default="none"` Generosamente

Sin él, cada VT activa el desvanecimiento del navegador en **cada** transición — Suspense se resuelve, `useDeferredValue` se actualiza, revalidaciones en segundo plano. Siempre usa `default="none"` y habilita explícitamente solo los disparadores deseados.

### Dos Patrones Coexisten

**Patrón A — Deslizamientos direccionales:** VT claveado por tipo en cada página, se activa durante la navegación.
**Patrón B — Revelaciones de Suspense:** Props de cadena simples, se activa cuando cargan los datos (sin tipo).

Coexisten porque se activan en momentos diferentes. `default="none"` en ambos evita interferencia cruzada. Siempre combina `enter` con `exit`. Coloca los VT direccionales en componentes de página, no en diseños.

### Limitación de VT Anidado

Cuando un VT padre sale, los VT anidados dentro de él **no** activan su propia entrada/salida — solo el VT más externo anima. Las animaciones escalonadas por elemento durante la navegación de página no son posibles hoy. Ve [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (flag `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones del App Router, Componentes del Servidor), ve `references/nextjs.md`.

---

## Accesibilidad

Siempre agrega el CSS de movimiento reducido de `references/css-recipes.md` a tu hoja de estilos global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, tiempo de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones del App Router y detalles de Componentes del Servidor.

## Documento Compilado Completo

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
