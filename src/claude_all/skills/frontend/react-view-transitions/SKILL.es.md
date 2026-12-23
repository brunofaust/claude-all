---
name: vercel-react-view-transitions
description: "Use al agregar transiciones de página, animaciones de cambio de ruta o elementos compartidos en React/Next.js con la API de View Transition (el componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transiciones de View de React

Anime entre estados de UI usando el `document.startViewTransition` nativo del navegador. Declara *qué* con `<ViewTransition>`, dispara *cuándo* con `startTransition` / `useDeferredValue` / `Suspense`, controla *cómo* con clases CSS. Los navegadores sin compatibilidad omiten las animaciones de forma elegante.

## Cuándo Animar

Cada `<ViewTransition>` debe comunicar una relación espacial o continuidad. Si no puedes articular lo que comunica, no lo agregues.

Implemente **todos** los patrones aplicables de esta lista, en este orden:

| Prioridad | Patrón | Lo que comunica |
|----------|---------|---------------------|
| 1 | Elemento compartido (`name`) | "Mismo elemento — yendo más profundo" |
| 2 | Revelación de Suspense | "Datos cargados" |
| 3 | Identidad de lista (`key` por elemento) | "Mismos elementos, nuevo arreglo" |
| 4 | Cambio de estado (`enter`/`exit`) | "Algo apareció/disparó" |
| 5 | Cambio de ruta (nivel de diseño) | "Yendo a un lugar nuevo" |

Este es un orden de implementación, no una lista de "elige uno". Implemente cada patrón que se ajuste a la aplicación. Salte un patrón solo si la aplicación no tiene caso de uso para él.

### Elegiendo Estilo de Animación

| Contexto | Animación | Por qué |
|---------|-----------|-----|
| Navegación jerárquica (lista → detalle) | `nav-forward` / `nav-back` con clave | Comunica profundidad espacial |
| Navegación lateral (pestaña a pestaña) | `<ViewTransition>` simple (desvanecimiento) o `default="none"` | No hay profundidad que comunicar |
| Revelación de Suspense | props de cadena `enter`/`exit` | Contenido llegando |
| Revalidación / actualización en segundo plano | `default="none"` | Silencioso — ninguna animación necesaria |

Reserve diapositivas direccionales para navegación jerárquica (lista → detalle) y secuencias ordenadas (foto anterior/siguiente, carrusel, resultados paginados). Para secuencias ordenadas, la dirección comunica posición: "siguiente" se desliza desde la derecha, "anterior" desde la izquierda. La navegación lateral/desordenada (pestaña a pestaña) no debe usar diapositivas direccionales — implica falsamente profundidad espacial.

---

## Disponibilidad

- **Next.js:** No instale `react@canary` — el App Router ya incluye React canary internamente. `ViewTransition` funciona de inmediato. `npm ls react` puede mostrar una versión de aspecto estable; esto es esperado.
- **Sin Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` no está en React estable).
- Soporte de navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradación elegante en navegadores sin soporte.

---

## Flujo de Implementación

Al agregar transiciones de view a una aplicación existente, **siga `references/implementation.md` paso a paso.** Comience con la auditoría — no la salte. Copie las recetas CSS de `references/css-recipes.md` a su hoja de estilos global — no escriba su propio CSS de animación.

---

## Conceptos Core

### El Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React asigna automáticamente un `view-transition-name` único y llama a `document.startViewTransition` detrás de escena. Nunca llame a `startViewTransition` usted mismo.

### Gatilladores de Animación

| Gatillador | Cuando se dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` insertado por primera vez durante una Transición |
| **exit** | `<ViewTransition>` eliminado por primera vez durante una Transición |
| **update** | Mutaciones de DOM dentro de un `<ViewTransition>`. Con VTs anidados, la mutación se aplica al más interno |
| **share** | VT nombrado desmonta y otro con el mismo `name` monta en la misma Transición |

Solo `startTransition`, `useDeferredValue` o `Suspense` activan VTs. `setState` regular no anima.

### Regla de Colocación Crítica

`<ViewTransition>` solo activa enter/exit si aparece **antes de cualquier nodo DOM**:

```jsx
// Funciona
<ViewTransition enter="auto" exit="auto">
  <div>Contenido</div>
</ViewTransition>

// Quebrado — div envuelve el VT, suprimiendo enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Contenido</div>
  </ViewTransition>
</div>
```

---

## Estilizando con Clases de View Transition

### Props

Valores: `"auto"` (desvanecimiento cruzado del navegador), `"none"` (deshabilitado), `"class-name"` (CSS personalizado), o `{ [type]: value }` para animaciones específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Si `default` es `"none"`, todos los gatilladores están desactivados a menos que se enumeren explícitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de salida
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contenedor
- `::view-transition-image-pair(.class)` — par antiguo + nuevo

Véase `references/css-recipes.md` para recetas de animación listas para usar.

---

## Tipos de Transición

Marque transiciones con `addTransitionType` para que los VT puedan elegir diferentes animaciones según el contexto. Llámelo varias veces para apilar tipos — diferentes VTs en el árbol reaccionan a diferentes tipos:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Pase un objeto para asignar tipos a clases CSS. Funciona en `enter`, `exit` y **share**:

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

`enter` y `exit` no tienen que ser simétricos. Por ejemplo, desvanecer al entrar pero salir deslizando direccionalmente:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requiere una clave `default` en el objeto.

Para aplicaciones con múltiples páginas, extraiga el VT con clave de tipo en un envoltorio reutilizable:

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

### `router.back()` y Botón de Atrás del Navegador

`router.back()` y los botones de atrás/adelante del navegador **no** disparan transiciones de view (`popstate` es síncrono, incompatible con `startViewTransition`). Use `router.push()` con una URL explícita en su lugar.

### Tipos y Suspense

Los tipos están disponibles durante la navegación pero **no** durante revelaciones posteriores de Suspense (transiciones separadas, sin tipo). Use mapas de tipo para enter/exit a nivel de página; use props de cadena simples para revelaciones de Suspense.

---

## Transiciones de Elemento Compartido

Mismo `name` en dos VTs — uno desmontando, uno montando — crea un morph de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// En la otra vista — mismo nombre
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Solo un VT con un `name` dado puede estar montado a la vez — use nombres únicos (`photo-${id}`). Cuidado con componentes reutilizables: si un componente con un VT nomeado se renderiza tanto en un modal/popover como en una página, ambos montan simultáneamente y rompen el morph. O bien haga el nombre condicional (vía prop) o mueva el VT nomeado del componente compartido al consumidor específico.
- `share` tiene prioridad sobre `enter`/`exit`. Piense en cada camino de navegación: cuando no se forma un par coincidente (por ejemplo, la página de destino no tiene el mismo nombre), `enter`/`exit` se dispara en su lugar. Considere si el elemento necesita una animación de respaldo para esos caminos.
- Nunca use una salida de desvanecimiento en páginas con morphs compartidos — use un deslizamiento direccional en su lugar.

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

Disparar dentro de `startTransition`. Evite wrappers `<div>` entre la lista y el VT.

### Componiendo Elementos Compartidos con Identidad de Lista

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

El VT externo maneja animaciones de reordenamiento/entrada de lista. El VT interno maneja el morph de elemento compartido entre rutas. Si falta alguna capa, esa animación simplemente no ocurre.

### Forzar Reingreso con `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Si envuelve `<Suspense>`, cambiar `key` remonta el límite y vuelve a obtener datos.

### Suspense de Respaldo a Contenido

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

Para más patrones, vea `references/patterns.md`.

---

## Cómo Interactúan Múltiples VTs

Cada VT correspondiente al disparador se activa simultáneamente en un solo `document.startViewTransition`. Los VTs en **diferentes** transiciones (navegación frente a resolución posterior de Suspense) no compiten.

### Use `default="none"` Generosamente

Sin él, cada VT activa el desvanecimiento cruzado del navegador en **cada** transición — resolución de Suspense, actualizaciones de `useDeferredValue`, revalidaciones en segundo plano. Siempre use `default="none"` y habilite explícitamente solo los disparadores deseados.

### Dos Patrones Coexisten

**Patrón A — Diapositivas direccionales:** VT con clave de tipo en cada página, se activa durante la navegación.
**Patrón B — Revelaciones de Suspense:** Props de cadena simples, se activa cuando se cargan los datos (sin tipo).

Coexisten porque se activan en momentos diferentes. `default="none"` en ambos evita interferencia cruzada. Siempre combine `enter` con `exit`. Coloque VTs direccionales en componentes de página, no en diseños.

### Limitación de VT Anidado

Cuando un VT padre sale, los VT anidados dentro de él **no** activan su propio enter/exit — solo el VT más externo anima. Las animaciones escalonadas por elemento durante la navegación de página no son posibles hoy. Véase [react#36135](https://github.com/facebook/react/pull/36135) para una corrección experimental de opt-in.

---

## Integración con Next.js

Para la configuración de Next.js (bandera `experimental.viewTransition`, prop `transitionTypes` en `next/link`, patrones de App Router, detalles de Server Component), consulte `references/nextjs.md`.

---

## Accesibilidad

Siempre agregue el CSS de movimiento reducido de `references/css-recipes.md` a su hoja de estilos global.

---

## Archivos de Referencia

- **`references/implementation.md`** — Flujo de implementación paso a paso.
- **`references/patterns.md`** — Patrones, temporización de animación, API de eventos, solución de problemas.
- **`references/css-recipes.md`** — Recetas de animación CSS listas para usar.
- **`references/nextjs.md`** — Patrones de App Router de Next.js y detalles de Server Component.

## Documento Compilado Completo

Para la guía completa con todos los archivos de referencia expandidos: `AGENTS.md`
