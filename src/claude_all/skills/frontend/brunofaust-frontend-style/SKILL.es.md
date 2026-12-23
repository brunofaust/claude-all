---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, tests, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

El equivalente frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajo profundo en esa área.

**El minimalismo también se aplica aquí.** El default es el componente más simple que satisface el requisito ACTUAL —
sin abstracción especulativa, sin ceremonia de prop-drilling, sin wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es agnóstico al lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, liste todo lugar que alcanza el cambio: llamadores, tests, fixtures, config, exports. Luego tome
la primera opción que funcione completamente: omita lo que no se pidió (nómbrelo en una línea) → reutilice un
componente, hook o patrón ya en el repo (un componente de la casa vence a un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un
paquete para unas pocas líneas. Correcciones de bugs: grep en todo llamador y corrija la causa raíz una vez en el
componente o hook compartido. Borrar vence a agregar; sin props o variantes "para después"; código movido mantiene
su validación, estados de error y loading. Nunca corte validación en límites de confianza, seguridad o
accesibilidad. Termine cada respuesta con una línea sobre qué se omitió o quedó sin revisar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en runtime en cada frontera (el equivalente
frontend de Pydantic, ej. zod — nunca confíe en payload crudo de API), sin fallbacks silenciosos o
valores por defecto hardcodeados para datos requeridos, sin singletons a nivel de módulo manteniendo estado por-usuario
o por-tenant (una instancia de servidor reutilizada puede filtrar datos de un tenant a otro), y cada quality gate (tsc, eslint, tests, `prek.toml.example`) siempre aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "run on mount". La mayoría de effects que buscas son un bug.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → server-state → context →
   global. Buscar estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   profiler muestre costo real, no preventivamente.
4. **Nunca renderice HTML no sanitizado**; allowlist de esquema en toda URL; sesiones en cookies
   `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe comportamiento, no implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, mock en
   la capa de red (MSW), sin tests de snapshot.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, labels reales, gestión de foco, y
   caminos de teclado son parte de "listo".

## Tabla de referencias

| Si usted está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación de estado, estado derivado, closures stale, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo tests frontend — prioridad de query RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido de usuario, manejando tokens/sesiones/env vars, definiendo CSP, embebiendo scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de ship (el checklist de juicio `/ship` + `/ship-pr` corre) | [`references/audit.md`](references/audit.md) |
| Config de hook de referencia — un `prek.toml` completo y comentado conectando higiene del repo + los gates tsc/eslint/prettier/knip/audit que esta skill asume corriendo. Cópielo a la raíz de su repo **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Performance** — memoización, tamaño del bundle, data fetching, Server Components, streaming | la skill **`vercel-react-best-practices`** *(vendored de Vercel — mantenida en su lugar para que updates upstream sigan fluyendo; 75 archivos de regla bajo su `rules/`)* |
| **Composición** — compound components, render props, context providers, APIs de componente flexibles | la skill **`vercel-composition-patterns`** *(vendored)* |
| **Animación** — View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisión Accesibilidad / UX** — checklist Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendored)* |

**Por qué cuatro son referenciadas, no incorporadas.** Esas skills son **vendored** — mantenidas byte-identical
al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí haría fork permanente.
Se quedan instaladas junto a esta skill (declaradas en `claude-all.json`, así que instalar esta
las instala), y esta skill es el punto de entrada único que enruta a ellas.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para computar estado derivado → compute durante el render.
- ❌ `useEffect` para resetear estado en cambio de prop → `key={id}`.
- ❌ Array `index` como `key` para lista reordenable/filtrada.
- ❌ Buscar context/estado global antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` en blanco "para performance" sin medición.
- ❌ `dangerouslySetInnerHTML` en nada no sanitizado por DOMPurify.
- ❌ `href`/`src` crudo de dato de usuario (allowlist del esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Variable de env sin prefijo del framework en código cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando query de role/label funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Tests de snapshot como aserción primaria.
- ❌ `<div onClick>` donde `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con sistema externo
- [ ] Estado en el nivel más bajo que funciona; sin context/global prematuro
- [ ] `key`s estables, basadas en identidad (nunca array index en listas dinámicas)
- [ ] Ninguna memoización sin motivo medido
- [ ] Contenido de usuario sanitizado; URLs con allowlist de esquema; ningún token en web storage
- [ ] Elementos semánticos + labels; camino de teclado y foco manejados
- [ ] Tests asertando comportamiento (queries de role, `userEvent`, MSW) — no snapshots
- [ ] Sin abstracción especulativa — un wrapper/prop/context que no sirve necesidad presente se borra
