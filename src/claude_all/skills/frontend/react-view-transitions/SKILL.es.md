---
name: vercel-react-view-transitions
description: "Use al agregar transiciones de página, animaciones de cambio de ruta o de elemento compartido en React/Next.js con la API de View Transition (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de Vista de React

Anime entre estados de la UI usando el `document.startViewTransition` nativo del navegador. Declare *qué* con `<ViewTransition>`, dispare *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controle *cómo* con clases CSS. Los navegadores sin soporte omiten las animaciones de forma elegante.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puede articular lo que comunica, no lo agregue.

Implemente **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Lo que comunica |
|-----------|--------|-----------------|
| 1 | **Elemento compartido** (`name`) | "Mismo objeto — profundizando" |
| 2 | **Revelación de Suspense** | "Datos cargados" |
| 3 | **Identidad de lista** (`key` por elemento) | "Mismos elementos, nuevo orden" |
| 4 | **Cambio de estado** (`enter`/`exit`) | "Algo apareció/disparició" |
| 5 | **Cambio de ruta** (nivel de diseño) | "Yendo a un lugar nuevo" |

Este es un orden de implementación, no una lista "elige uno". Implemente cada patrón que se ajuste a la aplicación. Salte solo un patrón si la aplicación no tiene un caso de uso para él.

### Elección del Estilo de Animación

| Contexto | Animación | Por qué |
|----------|-----------|---------|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` con clave de tipo | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | `<ViewTransition>` simple (desvanecimiento) o `default="none"` | No hay profundidad que comunicar |
| Revelación de Suspense | Props de cadena `enter`/`exit` | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — no se necesita animación |

Reserve las diapositivas direccionales para la navegación jerárquica (lista → detalle) y secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica la posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/desordenada (pestaña a pestaña) no debe usar diapositivas direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No instale **`react@canary`** — el App Router ya incluye React canary internamente. `ViewTransition` funciona de forma predeterminada. `npm ls react` puede mostrar una versión de aspecto estable; esto es esperado.
- **Sin Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Soporte del navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores no compatibles.

---

## Flujo de Implementación

Al agregar transiciones de vista a una aplicación existente, **siga `references/implementation.md` paso a paso.** Comience con la auditoría — no la omita. Copie las recetas de CSS de `references/css-recipes.md` a la hoja de estilos global — no escriba su propio CSS de animación.

---

## Conceptos Básicos

### El Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` en segundo plano. Nunca llame a `startViewTransition` usted mismo.

### Desencadenadores de Animación

| Desencadenador | Cuando se dispara |
|--------------|------------------|
| **enter** | `<ViewTransition>` insertado por primera vez durante una Transición |
| **exit** | `<ViewTransition>` eliminado por primera vez durante una Transición |
| **update** | Mutaciones del DOM dentro de un `<ViewTransition>`. Con VTs anidados, la mutación se aplica al más interno |
| **share** | Un VT con nombre se desmonta y otro con el mismo `name` se monta en la misma Transición |

Solo `startTransition`, `useDeferredValue` o `Suspense` activan VTs. El `setState` normal no anima.

### Regla de Colocación Crítica

`<ViewTransition>` solo activa enter/exit si aparece **antes de cualquier nodo del DOM**:

```jsx
// Funciona
<ViewTransition enter="auto" exit="auto">
  <div>Contenido</div>
</ViewTransition>

// Roto — el div envuelve el VT, suprimiendo enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Contenido</div>
  </ViewTransition>
</div>
```

---

## Estilo con Clases de Transición de Vista

### Props

Valores: `"auto"` (desvanecimiento cruzado del navegador), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los desencadenadores están desactivados a menos que se enumeren explícitamente.

### Pseudoclases CSS

- `::view-transition-old(.class)` — instantánea saliente
- `::view-transition-new(.class)` — instantánea entrante
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par antiguo + nuevo

Consulte `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Etiquete transiciones con `addTransitionType` para que los VT elijan diferentes animaciones según el contexto. Llámelo varias veces para apilar tipos — diferentes VTs en el árbol reaccionan a diferentes tipos:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pase un objeto para asignar tipos a clases CSS. Funciona en `enter`, `exit` **y** `share`:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, desvanecimiento de entrada pero diapositiva direccional de salida:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con varias páginas, extraiga el VT con clave de tipo en un envoltorio reutilizable:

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

`router.back()` y los botones atrás/adelante del navegador **no** activan transiciones de vista (`popstate` es síncrono, incompatible con `startViewTransition`). Use `router.push()` con una URL explícita en su lugar.

### Tipos y Suspense

Los tipos están disponibles durante la navegación pero **no** durante revelaciones de Suspense posteriores (transiciones separadas, sin tipo). Use mapas de tipo para enter/salida a nivel de página; use props de cadena simples para revelaciones de Suspense.

---

## Transiciones de Elemento Compartido

El mismo `name` en dos VTs — uno desmontando, otro montando — crea una morfología de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra vista — mismo nombre
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo un VT con un `name` dado puede estar montado a la vez — use nombres únicos (`photo-${id}`). Vigile los componentes reutilizables: si un componente con un VT nombrado se renderiza tanto en un modal/popover *y* en una página, ambos se montan simultáneamente y rompen la morfosis. Haga el nombre condicional (vía prop) o mueva el VT nombrado fuera del componente compartido al consumidor específico.
- `share` tiene prioridad sobre `enter`/`exit`. Analice cada ruta de navegación: cuando no se forma un par coincidente (por ejemplo, la página de destino no tiene el mismo nombre), `enter`/`exit` se dispara en su lugar. Considere si el elemento necesita una animación de respaldo para esas rutas.
- Nunca use una salida de desvanecimiento en páginas con morfosis compartidas — use una diapositiva direccional en su lugar.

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

Disparador dentro de `startTransition`. Evite envoltorios `<div>` entre lista y VT.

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

El VT externo maneja las animaciones de reordenamiento/entrada de lista. El VT interno maneja la morfosis de elemento compartido entre rutas. Faltar cualquiera de las dos capas significa que esa animación silenciosamente no ocurre.

### Forzar Reingreso con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Precaución:** Si envuelve `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Reserva de Suspense a Contenido

Desvanecimiento cruzado simple:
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

Para más patrones, consulte `references/patterns.md`.

---

## Cómo Interactúan Múltiples VTs

Cada VT que coincida con el desencadenador se dispara simultáneamente en un solo `document.startViewTransition`. Los VT en **diferentes** transiciones (navegación vs resolución de Suspense posterior) no compiten.

### Use `default="none"` Generosamente

Sin él, cada VT dispara el desvanecimiento cruzado del navegador en **cada** transición — Suspense se resuelve, `useDeferredValue` se actualiza, revalidaciones en segundo plano. Siempre use `default="none"` y habilite explícitamente solo los desencadenadores deseados.

### Dos Patrones Coexisten

**Patrón A — Diapositivas direccionales:** VT con clave de tipo en cada página, se dispara durante la navegación.
**Patrón B — Revelaciones de Suspense:** Props de cadena simples, se dispara cuando se cargan los datos (sin tipo).

Coexisten porque se disparan en momentos diferentes. `default="none"` en ambos previene interferencias cruzadas. Siempre empareje `enter` con `exit`. Coloque VTs direccionales en componentes de página, no en diseños.

### Limitación de VT Anidados

Cuando un VT padre sale, los VT anidados dentro de él **no** disparan su propio enter/exit — solo el VT más externo anima. Las animaciones escalonadas por elemento durante la navegación de página no son posibles hoy. Consulte [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental de opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (bandera `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones de App Router, detalles de Componentes del Servidor), consulte `references/nextjs.md`.

---

## Accesibilidad

Agregue siempre el CSS de movimiento reducido de `references/css-recipes.md` a su hoja de estilos global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, temporización de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones de App Router de Next.js y detalles de Componentes del Servidor.

## Documento Completo Compilado

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
