---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Frontend Style Guide (condensed)

El equivalente frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo se aplica aquí también.** El estándar es el componente más simple que satisface el REQUISITO ACTUAL
— ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; el objetivo allí se traduce directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome
la primera opción que funcione completamente: omita lo que no se preguntó (nómbrelo en una línea) → reutilice un
componente, hook o patrón de la casa ya en el repo (un componente de la casa vence un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el mínimo de código nuevo. Nunca agregue un
paquete para unas cuantas líneas. Correcciones de errores: grep en todos los llamadores y corrija la causa raíz una vez en
el componente o hook compartido. La eliminación vence a la adición; ninguna prop o variante "para después"; el código movido conserva sus
estados de validación, error y carga. Nunca corte la validación en límites de confianza, seguridad o
accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente
frontend a Pydantic, por ejemplo, zod — nunca confíe en un payload crudo de API), ningún fallback silencioso o
valores predeterminados hardcodeados para datos obligatorios, ningún singleton de nivel de módulo manteniendo estado por usuario o
por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y todo gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que alcanza es un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → server-state → context →
   global. Alcanzar estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador de React 19). Alcance `useMemo`/`useCallback`/`memo` cuando un
   profiler muestre un costo real, no preventivamente.
4. **Nunca renderice HTML no sanitario**; allowlist todo esquema de URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, mocke en
   la capa de red (MSW), ninguna prueba de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, manejo de foco y
   caminos de teclado forman parte de "hecho".

## Tabla de Referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/env vars, definiendo un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo modificado antes de enviar (el checklist de juicio `/ship` + `/ship-pr` ejecutado) | [`references/audit.md`](references/audit.md) |
| Config de hook de referencia — un `prek.toml` completo y comentado que cablea la higiene del repo + los gates tsc/eslint/prettier/knip/audit que esta skill asume están ejecutando. Copíelo a la raíz de su repo **y renómbrelo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la skill **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componente | la skill **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendida)* |
| **Accesibilidad / revisión UX** — el checklist de Directrices de Interfaz Web | la skill **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no duplicadas.** Esas skills están **vendidas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto con esta skill (declaradas en `claude-all.json`, entonces instalar esta
instala ellas), y esta skill es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputelo durante el render.
- ❌ `useEffect` para resetear estado al cambiar una prop → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrada.
- ❌ Alcanzando estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizado "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en cualquier cosa no sanitaria por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (allowlist el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por framework en el código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como la afirmación principal.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitario; URLs allowlistadas; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; camino de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
