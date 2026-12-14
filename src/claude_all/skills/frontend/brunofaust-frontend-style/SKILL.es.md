---
name: brunofaust-frontend-style
description: >-
  Úselo antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de estilo de frontend (resumida)

La contraparte de frontend de `brunofaust-python-style`: **un único punto de entrada** para el trabajo en React y en el navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisfaga el requisito ACTUAL
—sin abstracción especulativa, sin ceremonia de perforación de props, sin envoltorio que solo reenvíe.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, enumere cada lugar al que llega el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Después adopte
la primera opción que funcione por completo: omita lo que no se solicitó (nómbrelo en una línea) → reutilice un componente de la casa,
hook o patrón ya presente en el repositorio (un componente de la casa prevalece sobre un widget nativo) → la
plataforma/navegador o el framework → una dependencia instalada → el mínimo código nuevo. Nunca añada un
paquete por unas pocas líneas. Correcciones de errores: busque (grep) cada llamador y corrija la causa raíz una vez en el componente
compartido o hook. La eliminación prevalece sobre la adición; sin props ni variantes "para después"; el código movido conserva sus
estados de validación, error y carga. Nunca recorte la validación en límites de confianza, seguridad o
accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o no se verificó.

**Las reglas del proyecto prevalecen sobre el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente
de frontend de Pydantic, por ejemplo zod — nunca confíe en un payload bruto de API), sin respaldos silenciosos ni
valores predeterminados codificados de forma fija para datos obligatorios, sin singletons a nivel de módulo con estado por usuario o
por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios centrales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no para estado derivado, no para
   restablecimiento al cambiar una prop (use `key={id}`), no para "ejecutar al montar". La mayoría de los efectos que busca es un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado en el servidor → contexto →
   global. Recurrir primero al estado global es el error arquitectónico más común.
3. **No memorice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML sin sanitizar**; aplique lista permitida de esquemas a cada URL; sesiones en
   cookies `HttpOnly; Secure; SameSite`, nunca en `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, mock en
   la capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, etiquetas reales, gestión del foco y
   rutas de teclado son parte de "terminado".

## Tabla de referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, cierres obsoletos, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas de RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, gestionando tokens/sesiones/variables de entorno, configurando un CSP, incrustando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviarlo (la lista de verificación de juicio que ejecutan `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta la higiene del repositorio + las puertas tsc/eslint/prettier/knip/audit que esta skill presupone en ejecución. Cópielo a la raíz de su repositorio **y renómbrelo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la skill **`vercel-react-best-practices`** *(con origen vendored de Vercel — se mantiene en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas en su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la skill **`vercel-composition-patterns`** *(vendored)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisión de accesibilidad / UX** — la lista de verificación Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendored)* |

**Por qué se referencian cuatro, no se incorporan.** Esas skills son **vendored** — se mantienen idénticas byte a byte al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, de modo que instalar esta
las instala), y esta skill es el único punto de entrada que enruta hacia ellas.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → calcúlelo durante el renderizado.
- ❌ `useEffect` para restablecer el estado al cambiar una prop → `key={id}`.
- ❌ `index` de array como `key` para una lista reordenable/filtrable.
- ❌ Recurrir a contexto/estado global antes de intentar estado local + elevación.
- ❌ `useMemo`/`useCallback`/`memo` genéricos "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en cualquier cosa no sanitizada por DOMPurify.
- ❌ Un `href`/`src` bruto procedente de datos del usuario (aplique lista permitida al esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta por rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde corresponde un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; sin contexto/global prematuro
- [ ] `key`s estables y basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Sin memoización sin un motivo medido
- [ ] Contenido del usuario sanitizado; URLs con lista permitida de esquemas; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco gestionados
- [ ] Pruebas que verifican el comportamiento (consultas por rol, `userEvent`, MSW) — no snapshots
- [ ] Sin abstracción especulativa — un envoltorio/prop/contexto que no sirve a una necesidad presente se elimina
