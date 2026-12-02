---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

La contraparte frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvíe.

→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; los destinos allí se traducen directamente a componentes).

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que recurres es un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto →
   global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no de antemano.
4. **Nunca renderices HTML no sanitizado**; permite URLs por esquema; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Prueba comportamiento, no implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en
   la capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y
   caminos de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación del estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditar un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` ejecuta) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta skill asume que están ejecutando. Copia a la raíz de tu repositorio **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Componentes de Servidor, streaming | la skill **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la skill **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la skill **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro son referenciadas, no dobladas.** Esas skills son **vendidas** — mantenidas idénticas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, entonces instalar esta
instala ellas), y esta skill es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → calcula durante el renderizado.
- ❌ `useEffect` para restablecer estado en cambio de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrable.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generales "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no saneado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permite URLs del esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefixada por framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables, basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario saneado; URLs permitidas por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; camino de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad actual se elimina
