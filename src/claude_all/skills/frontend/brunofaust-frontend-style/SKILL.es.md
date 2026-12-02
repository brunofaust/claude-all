---
name: brunofaust-frontend-style
description: >-
  Use antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

El equivalente en frontend a `brunofaust-python-style`: **un punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.

→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

## Principios Fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "run on mount". La mayoría de los efectos que alcanzas son un bug.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto →
   global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no de forma preventiva.
4. **Nunca renderice HTML no sanitizado**; allowlist de esquema para cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simulación en
   la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de enfoque y
   rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, closures obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/env vars, definiendo un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` ejecuta) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están en ejecución. Copíelo a la raíz de su repositorio **y renámbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la habilidad **`vercel-react-best-practices`** *(vendido de Vercel — mantenido en su lugar para que las actualizaciones upstream continúen fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendido)* |
| **Animación** — la API de View Transition, `<ViewTransition>`, `addTransitionType`, integración Next.js | la habilidad **`vercel-react-view-transitions`** *(vendido)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendido)* |

**Por qué cuatro están referenciados, no doblados.** Esas habilidades están **vendidas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto con esta habilidad (declaradas en `claude-all.json`, así que instalar esta una
instala ellas), y esta habilidad es el único punto de entrada que las dirige.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cámbielo durante la renderización.
- ❌ `useEffect` para restablecer el estado en cambio de prop → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrable.
- ❌ Alcanzar estado de contexto/global antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en cualquier cosa no sanitizada por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (allowlist del esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de instantánea como la aserción principal.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs con allowlist de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y enfoque manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
