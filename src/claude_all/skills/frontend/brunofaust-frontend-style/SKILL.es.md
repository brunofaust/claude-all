---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (resumida)

El equivalente frontend a `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el
REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   restablecer-al-cambiar-prop (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que usa son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto →
   global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no de forma preventiva.
4. **Nunca renderice HTML no desinfectado**; permita el esquema de cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en
   la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de enfoque y
   rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditar un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` ejecuta) | [`references/audit.md`](references/audit.md) |
| Configuración de referencia de hook — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están en ejecución. Cópielo a la raíz de su repositorio **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del paquete, obtención de datos, Componentes de Servidor, transmisión | la habilidad **`vercel-react-best-practices`** *(vendoriado de Vercel — mantenido en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendoriado)* |
| **Animación** — la API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendoriado)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de las Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendoriado)* |

**Por qué se referencian cuatro, no se doblan.** Esas habilidades son **vendoriadas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta
las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → calcule durante el render.
- ❌ `useEffect` para restablecer estado al cambiar prop → `key={id}`.
- ❌ Índice de array como `key` para una lista reordenable/filtrada.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizado "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no desinfectado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permita el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código de cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de instantánea como la aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido del usuario desinfectado; URLs con esquema permitido; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y enfoque manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
