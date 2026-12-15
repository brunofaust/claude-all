---
name: brunofaust-frontend-style
description: >-
  Usar antes de editar o revisar el frontend en componentes de React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de estilo frontend (resumida)

El equivalente frontend de `brunofaust-python-style`: **un único punto de entrada** para el trabajo con React y navegador,
con cada dimensión en su propia referencia. Lee la referencia correspondiente antes del trabajo profundo en esa área.

**El minimalismo también aplica aquí.** La opción por defecto es el componente más simple que satisface el requisito actual
— sin abstracción especulativa, sin ceremonia de prop-drilling, sin wrapper que solo reenvía valores.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio no depende del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, enumera cada lugar que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Después toma
la primera opción que funcione por completo: omite lo que no se pidió (nómbralo en una línea) → reutiliza un componente de la casa,
hook o patrón ya presente en el repositorio (un componente de la casa vale más que un widget nativo) → la
plataforma/navegador o el framework → una dependencia instalada → el mínimo código nuevo. Nunca añadas un
paquete para unas pocas líneas. Correcciones de errores: busca cada llamador y corrige la causa raíz una vez en el componente
compartido o hook. Eliminar vale más que añadir; sin props ni variantes «para después»; el código movido conserva sus
estados de validación, error y carga. Nunca recortes la validación en límites de confianza, seguridad o
accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o no se verificó.

**Las reglas del proyecto prevalecen sobre el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente frontend
de Pydantic, por ejemplo zod — nunca confíes en un payload crudo de la API), sin fallbacks silenciosos ni
valores predeterminados hardcodeados para datos obligatorios, sin singletons a nivel de módulo que guarden estado por usuario o
por tenant (una instancia reutilizada de servidor puede filtrar los datos de un tenant a otro), y toda puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) se aplica siempre.

## Principios básicos

1. **`useEffect` es para sincronizar con un sistema externo** — no para estado derivado, no para
   reiniciar al cambiar una prop (usa `key={id}`), no para «ejecutar al montar». La mayoría de los efectos que buscas son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → subir → URL → estado del servidor → contexto →
   global. Recurrir primero al estado global es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   profiler muestre un coste real, no preventivamente.
4. **Nunca renderices HTML sin sanitizar**; aplica allowlist de esquema a cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca en `localStorage`.
5. **Prueba comportamiento, no implementación** — `getByRole` primero, `userEvent` en lugar de `fireEvent`, mock en la
   capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, etiquetas reales, gestión del foco y
   rutas de teclado forman parte de «terminado».

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, stale closures, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas frontend — prioridad de consultas RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido de usuario, tratando tokens/sesiones/variables de entorno, definiendo un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de entregar (la checklist de juicio que ejecutan `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta la higiene del repositorio + las puertas tsc/eslint/prettier/knip/audit que esta skill supone en marcha. Cópialo a la raíz de tu repositorio **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la skill **`vercel-react-best-practices`** *(vendored desde Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, providers de contexto, APIs flexibles de componentes | la skill **`vercel-composition-patterns`** *(vendored)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisión de accesibilidad / UX** — la checklist de Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendored)* |

**Por qué cuatro se referencian, no se incorporan.** Esas skills son **vendored** — mantenidas idénticas byte a byte
al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Siguen instaladas junto a esta skill (declaradas en `claude-all.json`, de modo que instalar esta instala
aquellas), y esta skill es el punto de entrada único que enruta hacia ellas.

## Reglas rápidas — qué no hacer

- ❌ `useEffect` para calcular estado derivado → calcúlalo durante el renderizado.
- ❌ `useEffect` para reiniciar el estado al cambiar una prop → `key={id}`.
- ❌ El `index` de un array como `key` en una lista reordenable/filtrable.
- ❌ Recurrir a contexto/estado global antes de probar estado local + subirlo.
- ❌ `useMemo`/`useCallback`/`memo` genéricos «por rendimiento» sin medición.
- ❌ `dangerouslySetInnerHTML` sobre cualquier elemento no sanitizado con DOMPurify.
- ❌ Un `href`/`src` crudo procedente de datos de usuario (aplica allowlist al esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta por rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde corresponde un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; sin contexto/global prematuro
- [ ] `key`s estables y basadas en identidad (nunca el índice de array en listas dinámicas)
- [ ] Sin memoización sin una razón medida
- [ ] Contenido de usuario sanitizado; URLs con allowlist de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco tratados
- [ ] Pruebas que validan comportamiento (consultas por rol, `userEvent`, MSW) — no snapshots
- [ ] Sin abstracción especulativa — un wrapper/prop/contexto que no sirve a una necesidad presente se elimina
