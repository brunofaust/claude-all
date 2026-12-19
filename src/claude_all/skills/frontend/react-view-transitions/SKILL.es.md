---
name: vercel-react-view-transitions
description: "Use cuando agregue transiciones de página, animaciones de cambio de ruta o elementos compartidos en React/Next.js con la View Transition API (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de View de React

Anime entre estados de UI usando el `document.startViewTransition` nativo del navegador. Declare *qué* con `<ViewTransition>`, dispare *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controle *cómo* con clases CSS. Los navegadores sin soporte omiten animaciones graciosamente.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puede articular qué comunica, no lo agregue.

Implemente **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Lo que comunica |
|----------|---------|-----------------|
| 1 | **Elemento compartido** (`name`) | "Mismo elemento — yendo más profundo" |
| 2 | **Revelación Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (per-item `key`) | "Mismos ítems, nuevo arreglo" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/disparó" |
| 5 | **Cambio de ruta** (layout-level) | "Yendo a un lugar nuevo" |

Este es un orden de implementación, no una lista de "escoger uno". Implemente cada patrón que se ajuste a la aplicación. Salte solo un patrón si la aplicación no tiene caso de uso para él.

### Elegir Estilo de Animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | Type-keyed `nav-forward` / `nav-back` | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | Bare `<ViewTransition>` (fade) o `default="none"` | Sin profundidad que comunicar |
| Revelación Suspense | `enter`/`exit` string props | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — ninguna animación necesaria |

Reserve slides direcionales para navegación jerárquica (lista → detalle) y secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/desordenada (pestaña a pestaña) no debe usar slides direcionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** **No** instale `react@canary` — el App Router ya incluye React canary internamente. `ViewTransition` funciona de inmediato. `npm ls react` puede mostrar una versión estable; esto es esperado.
- **Sin Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Soporte de navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación graciosa en navegadores sin soporte.

---

## Flujo de Implementación

Al agregar transiciones de view a una aplicación existente, **siga `references/implementation.md` paso a paso.** Comience con la auditoría — no la salte. Copie las recetas CSS de `references/css-recipes.md` a su hoja de estilos global — no escriba su propio CSS de animación.

---

## Conceptos Fundamentales

### El Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` internamente. Nunca llame a `startViewTransition` usted mismo.

### Gatilladores de Animación

| Gatillador | Cuando se activa |
|---------|--------------|
| **enter** | `<ViewTransition>` primero insertado durante una Transition |
| **exit** | `<ViewTransition>` primero removido durante una Transition |
| **update** | Mutaciones DOM dentro de un `<ViewTransition>`. Con VT anidados, mutación aplica al más interno |
| **share** | VT nombrado desmonta y otro con el mismo `name` monta en la misma Transition |

Solo `startTransition`, `useDeferredValue`, o `Suspense` activan VTs. `setState` regular no anima.

### Regla de Colocación Crítica

`<ViewTransition>` solo activa enter/exit si aparece **antes de cualquier nodo DOM**:

```jsx
// Funciona
<ViewTransition enter="auto" exit="auto">
  <div>Content</div>
</ViewTransition>

// Roto — div envuelve el VT, suprimiendo enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Content</div>
  </ViewTransition>
</div>
```

---

## Estilizando con Clases de Transición de View

### Props

Valores: `"auto"` (fade del navegador), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los triggers están desactivados a menos que se indiquen explícitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de salida
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par viejo + nuevo

Vea `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Etiquete transiciones con `addTransitionType` para que los VT elijan diferentes animaciones según el contexto. Llámelo varias veces para apilar tipos — diferentes VTs en el árbol reaccionan a tipos diferentes:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, fade in pero slide out direcional:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con múltiples páginas, extraiga el VT claveado por tipo en un wrapper reutilizable:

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

### `router.back()` y Botón Volver del Navegador

`router.back()` y los botones adelante/atrás del navegador **no** activan transiciones de view (`popstate` es síncrono, incompatible con `startViewTransition`). Use `router.push()` con una URL explícita.

### Tipos y Suspense

Los tipos están disponibles durante la navegación pero **no** durante revelaciones posteriores de Suspense (transiciones separadas, sin tipo). Use mapas de tipo para enter/exit a nivel de página; use props de cadena simples para revelaciones de Suspense.

---

## Transiciones de Elemento Compartido

El mismo `name` en dos VTs — una desmontando, otra montando — crea un morph de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra vista — mismo name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo una VT con un determinado `name` puede estar montada a la vez — use nombres únicos (`photo-${id}`). Cuidado con componentes reutilizables: si un componente con una VT nombrada se renderiza en un modal/ventana emergente *y* en una página, ambos montan simultáneamente y rompen el morph. O haga el nombre condicional (vía prop) o mueva la VT nombrada fuera del componente compartido al consumidor específico.
- `share` tiene prioridad sobre `enter`/`exit`. Analice cada ruta de navegación: cuando no se forma un par coincidente (por ejemplo, la página de destino no tiene el mismo nombre), `enter`/`exit` se activa en su lugar. Considere si el elemento necesita una animación de respaldo para esas rutas.
- Nunca use un fade-out de salida en páginas con morphs compartidos — use un slide direcional en su lugar.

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

Dispara dentro de `startTransition`. Evite wrappers `<div>` entre la lista y la VT.

### Componer Elementos Compartidos con Identidad de Lista

Los elementos compartidos y la identidad de lista son preocupaciones independientes — no confunda una con la otra. Cuando un elemento de lista contiene un elemento compartido (por ejemplo, una imagen que se transforma en una vista de detalle), use dos límites `<ViewTransition>` anidados:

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

La VT externa maneja el reordenamiento/entrada de lista. La VT interna maneja el morph de elemento compartido entre rutas. Perder cualquiera de las capas significa que esa animación silenciosamente no ocurre.

### Forzar Re-Enter con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Precaución:** Si envuelve `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Suspense Fallback to Content

Cross-fade simple:
```jsx
<ViewTransition>
  <Suspense fallback={<Skeleton />}><Content /></Suspense>
</ViewTransition>
```

Revelación direcional:
```jsx
<Suspense fallback={<ViewTransition exit="slide-down"><Skeleton /></ViewTransition>}>
  <ViewTransition enter="slide-up" default="none"><Content /></ViewTransition>
</Suspense>
```

Para más patrones, vea `references/patterns.md`.

---

## Cómo Múltiples VTs Interactúan

Cada VT que coincide con el gatillador se activa simultáneamente en un solo `document.startViewTransition`. Los VT en **diferentes** transiciones (navegación vs. posterior resolución de Suspense) no compiten.

### Use `default="none"` Generosamente

Sin él, cada VT activa el fade del navegador en **cada** transición — resolución de Suspense, actualizaciones de `useDeferredValue`, revalidaciones en segundo plano. Siempre use `default="none"` y active explícitamente solo los gatilladores deseados.

### Dos Patrones Coexisten

**Patrón A — Slides direcionales:** VT claveado por tipo en cada página, se activa durante la navegación.
**Patrón B — Revelaciones Suspense:** Props de cadena simples, se activa cuando cargan datos (sin tipo).

Coexisten porque se activan en momentos diferentes. `default="none"` en ambos evita interferencia cruzada. Siempre empareje `enter` con `exit`. Coloque VTs direcionales en componentes de página, no en diseños.

### Limitación de VT Anidado

Cuando un VT padre sale, los VT anidados dentro de él **no** activan sus propios enter/exit — solo el VT más externo anima. Las animaciones escalonadas por ítem durante la navegación de página no son posibles hoy. Vea [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental de opt-in.

---

## Integración con Next.js

Para configuración de Next.js (flag `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones de App Router, detalles de Server Component), vea `references/nextjs.md`.

---

## Accesibilidad

Siempre agregue el CSS de movimiento reducido de `references/css-recipes.md` a su hoja de estilos global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, tiempo de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones de App Router de Next.js y detalles de Server Component.

## Documento Completo Compilado

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
