---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo de Frontend (condensada)

El contraparte de frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere cada lugar al que llega el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: omita lo que no se preguntó (nómbralo en una línea) → reutilice un componente, hook o patrón de la casa ya en el repo (un componente de la casa supera un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un paquete para unas pocas líneas. Correcciones de bugs: haga grep a cada llamador y corrija la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ningún "para después" props o variantes; el código movido mantiene sus estados de validación, error y carga. Nunca corte la validación en límites de confianza, seguridad o accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente de frontend de Pydantic, por ejemplo zod — nunca confíe en una carga útil de API sin procesar), ningún valor por defecto hardcodeado para datos requeridos, ningún singleton de nivel de módulo que mantenga estado por usuario o por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y cada gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que recurre son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto →
   global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador React 19). Use `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML no sanitario**; permita en lista de permitidos cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en
   la capa de red (MSW), ninguna prueba de captura.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y
   rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación del estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` run) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repo + gates tsc/eslint/prettier/knip/audit que esta skill asume que están corriendo. Copie a la raíz de su repo **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la skill **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que los flujos de actualización continúen; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs de componentes flexibles | la skill **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendida)* |
| **Accesibilidad / revisión UX** — la lista de verificación Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no dobladas.** Esas skills están **vendidas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, así que instalar esta una
las instala), y esta skill es el único punto de entrada que las enruta.

## Reglas rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cámbielo durante la renderización.
- ❌ `useEffect` para restablecer estado al cambiar prop → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrable.
- ❌ Alcanzar estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitario por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permita el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta por rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de captura como aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves basadas en identidad estables (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitario; URLs permitidas en lista de permitidos; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas por rol, `userEvent`, MSW) — no capturas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente es eliminado
