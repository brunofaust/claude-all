---
name: brunofaust-frontend-style
description: >-
  Use antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

El equivalente al frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y el navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo se aplica aquí también.** El predeterminado es el componente más simple que satisfaga el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvíe.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: salte lo que no se preguntó (nómbrelo en una línea) → reutilice un componente, hook o patrón de la casa ya en el repo (un componente de la casa vence un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un paquete para unas pocas líneas. Correcciones de errores: grep en todos los llamadores y corrija la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ningún "para después" props o variantes; el código movido mantiene sus estados de validación, error y carga. Nunca corte validación en límites de confianza, seguridad o accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente al frontend de Pydantic, p. ej. zod — nunca confíe en una carga útil de API cruda), ningún respaldo silencioso o valores predeterminados hardcodeados para datos requeridos, ningún singleton a nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento en cambio de prop (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que alcanza son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (React 19 compiler). Alcance `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML sin sanitizar**; allowlist de esquema para cada URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simulación en la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de enfoque y rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si usted está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/env vars, definiendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repo + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están ejecutando. Copíelo a la raíz de su repo **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Server Components, streaming | la habilidad **`vercel-react-best-practices`** *(vendido de Vercel — mantenido en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendido)* |
| **Animación** — API de View Transition, `<ViewTransition>`, `addTransitionType`, integración Next.js | la habilidad **`vercel-react-view-transitions`** *(vendido)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendido)* |

**Por qué cuatro están referenciados, no doblados.** Esas habilidades están **vendidas** — mantenidas byte-idénticas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta una las instala), y esta habilidad es el punto de entrada único que las enruta.

## Quick rules — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputelo durante el renderizado.
- ❌ `useEffect` para restablecer estado en cambio de prop → `key={id}`.
- ❌ Índice de array como `key` para una lista reordenable/filtrable.
- ❌ Alcanzando estado contexto/global antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizado "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (allowlist el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefixada por framework en código cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de instantánea como la aserción principal.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves `key` estables y basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs con allowlist de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y enfoque manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
