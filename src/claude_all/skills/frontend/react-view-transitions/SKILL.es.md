---
name: vercel-react-view-transitions
description: "Usar al agregar transiciones de página, animaciones de cambio de ruta o elementos compartidos en React/Next.js con la API de Transición de Vista (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de Vista de React

Anime entre estados de interfaz usando `document.startViewTransition` nativo del navegador. Declara *qué* con `<ViewTransition>`, dispara *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controla *cómo* con clases CSS. Los navegadores sin soporte omiten las animaciones de forma elegante.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puedes articular lo que comunica, no lo agregues.

Implementa **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Lo que comunica |
|----------|---------|-----------------|
| 1 | **Elemento compartido** (`name`) | "Misma cosa — yendo más profundo" |
| 2 | **Revelación Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (`key` por ítem) | "Mismos ítems, nuevo arreglo" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/disparicionó" |
| 5 | **Cambio de ruta** (nivel de layout) | "Yendo a un lugar nuevo" |

Este es un orden de implementación, no una lista de "elige uno". Implementa cada patrón que se ajuste a la aplicación. Salta solo un patrón si la aplicación no tiene caso de uso para él.

### Elegiendo Estilo de Animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` con clave | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | `<ViewTransition>` simple (desvanecimiento) o `default="none"` | Sin profundidad que comunicar |
| Revelación Suspense | Props string `enter`/`exit` | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — sin animación necesaria |

Reserva deslizamientos direccionales para navegación jerárquica (lista → detalle) y secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/desordenada (pestaña a pestaña) no debe usar deslizamientos direccionales — esto implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No instales `react@canary` — el App Router ya incluye React canary internamente. `ViewTransition` funciona fuera de la caja. `npm ls react` puede mostrar una versión estable; esto es esperado.
- **Sin Next.js:** Instala `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Soporte de navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores no soportados.

---

## Flujo de Implementación

Al agregar transiciones de vista a una aplicación existente, **sigue `references/implementation.md` paso a paso.** Comienza con la auditoría — no la saltes. Copia las recetas CSS de `references/css-recipes.md` a tu hoja de estilos global — no escribas tu propio CSS de animación.

---

## Conceptos Principales

### El componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` entre bastidores. Nunca llames a `startViewTransition` tú mismo.

### Disparadores de Animación

| Disparador | Cuando se dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` primero insertado durante una Transición |
| **exit** | `<ViewTransition>` primero removido durante una Transición |
| **update** | Mutaciones DOM dentro de un `<ViewTransition>`. Con VTs anidados, la mutación se aplica al más interno |
| **share** | VT nombrado se desmonta y otro con el mismo `name` se monta en la misma Transición |

Solo `startTransition`, `useDeferredValue`, o `Suspense` activan VTs. `setState` regular no anima.

### Regla de Colocación Crítica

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

Valores: `"auto"` (desvanecimiento entre navegadores), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los disparadores están desactivados a menos que se indiquen explícitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de salida
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par viejo + nuevo

Consulta `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Etiqueta transiciones con `addTransitionType` para que los VTs elijan diferentes animaciones según el contexto. Llámalo varias veces para apilar tipos — diferentes VTs en el árbol reaccionan a diferentes tipos:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pasa un objeto para mapear tipos a clases CSS. Funciona en `enter`, `exit`, **y** `share`:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, desvanecer de entrada pero deslizar de salida direccionalmente:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con múltiples páginas, extrae el VT con clave de tipo en un envoltorio reutilizable:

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

Los tipos están disponibles durante la navegación pero **no** durante revelaciones posteriores de Suspense (transiciones separadas, sin tipo). Usa mapas de tipo para enter/salida de nivel de página; usa props string simples para revelaciones de Suspense.

---

## Transiciones de Elemento Compartido

Mismo `name` en dos VTs — uno desmontando, uno montando — crea un morfismo de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra vista — mismo name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo un VT con un `name` determinado puede estar montado a la vez — usa nombres únicos (`photo-${id}`). Cuidado con componentes reutilizables: si un componente con un VT con nombre se renderiza tanto en un modal/popover *y* en una página, ambos se montan simultáneamente y rompen el morfismo. O haz el nombre condicional (vía prop) o mueve el VT con nombre fuera del componente compartido al consumidor específico.
- `share` tiene prioridad sobre `enter`/`exit`. Piensa en cada camino de navegación: cuando no se forma un par coincidente (por ejemplo, la página de destino no tiene el mismo nombre), `enter`/`exit` se dispara en su lugar. Considera si el elemento necesita una animación de respaldo para esos caminos.
- Nunca uses un desvanecimiento de salida en páginas con morfismos compartidos — usa un deslizamiento direccional en su lugar.

---

## Patrones Comunes

### Entrada/Salida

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

Dispara dentro de `startTransition`. Evita envoltorios `<div>` entre la lista y el VT.

### Composición de Elementos Compartidos con Identidad de Lista

Los elementos compartidos y la identidad de lista son preocupaciones independientes — no confundas una con la otra. Cuando un elemento de lista contiene un elemento compartido (por ejemplo, una imagen que se transforma en una vista de detalle), usa dos límites `<ViewTransition>` anidados:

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

El VT externo maneja la reordenación/animación de entrada de la lista. El VT interno maneja el morfismo de elemento compartido entre rutas. Falta cualquiera de las capas significa que esa animación silenciosamente no sucede.

### Forzar Reingreso con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Si envuelves `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Respaldo de Suspense para Contenido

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

Para más patrones, consulta `references/patterns.md`.

---

## Cómo Interactúan Múltiples VTs

Cada VT correspondiente al disparador se activa simultáneamente en un único `document.startViewTransition`. Los VTs en **diferentes** transiciones (navegación vs resolución posterior de Suspense) no compiten.

### Usa `default="none"` Libremente

Sin él, cada VT activa el desvanecimiento del navegador en **cada** transición — resolución de Suspense, actualizaciones de `useDeferredValue`, revalidaciones en segundo plano. Siempre usa `default="none"` y habilita explícitamente solo los disparadores deseados.

### Dos Patrones Coexisten

**Patrón A — Deslizamientos direccionales:** VT con clave de tipo en cada página, se activa durante la navegación.
**Patrón B — Revelaciones Suspense:** Props string simples, se activan cuando cargan los datos (sin tipo).

Coexisten porque se activan en momentos diferentes. `default="none"` en ambos evita interferencia cruzada. Siempre combina `enter` con `exit`. Coloca VTs direccionales en componentes de página, no en diseños.

### Limitación de VT Anidado

Cuando un VT padre sale, los VTs anidados dentro de él **no** disparan sus propios enter/exit — solo el VT más externo anima. Las animaciones escalonadas por ítem durante navegación de página no son posibles hoy. Consulta [react#36135](https://github.com/facebook/react/pull/36135) para una solución experimental opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (flag `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones del App Router, detalles de Componentes de Servidor), consulta `references/nextjs.md`.

---

## Accesibilidad

Siempre agrega el CSS de movimiento reducido de `references/css-recipes.md` a tu hoja de estilos global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, temporización de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones del App Router de Next.js y detalles de Componentes de Servidor.

## Documento Completo Compilado

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
