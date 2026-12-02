---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

La contraparte frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

## Principios Fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que usa son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto → global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorice por defecto** (compiler de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un perfilador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML no sanitizado**; permita solo esquemas de URL en allowlist; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en la capa de red (MSW), ninguna prueba de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación de estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` ejecuta) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta asume están en ejecución. Copíelo a la raíz de su repositorio **y renámbrelo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la skill **`vercel-react-best-practices`** *(vendido de Vercel — mantenido en su lugar para que las actualizaciones upstream continúen fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs de componentes flexibles | la skill **`vercel-composition-patterns`** *(vendido)* |
| **Animación** — la API View Transition, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendido)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la skill **`web-design-guidelines`** *(vendido)* |

**Por qué cuatro están referenciados, no duplicados.** Esas skills están **vendidas** — mantenidas byte-identicas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, entonces instalar esta instala ellas), y esta skill es el único punto de entrada que enruta hacia ellas.

## Reglas Rápidas — Qué NO Hacer

- ❌ `useEffect` para calcular estado derivado → cálculo durante la renderización.
- ❌ `useEffect` para restablecer estado en cambio de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrable.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (allowlist el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo del framework en el código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de etiqueta/rol funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves `key` estables, basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs en allowlist; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
