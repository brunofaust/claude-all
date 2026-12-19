---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (resumida)

El equivalente frontend a `brunofaust-python-style`: **punto de entrada único** para trabajo con React y el navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el requisito ACTUAL — sin abstracción especulativa, sin ceremonia de prop-drilling, sin un envoltorio que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; el objetivo allí se traduce directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: omita lo que no se pidió (nómbralo en una línea) → reutilice un componente, hook o patrón de la casa ya en el repo (un componente de la casa vence a un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el código mínimo nuevo. Nunca agregue un paquete para unas pocas líneas. Correcciones de errores: haga grep en todos los llamadores y corrija la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ningún prop o tipo "para después"; el código movido conserva sus estados de validación, error y carga. Nunca elimine la validación en límites de confianza, seguridad o accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto tienen prioridad sobre el minimalismo**: esquemas validados en tiempo de ejecución en todos los límites (el equivalente frontend a Pydantic, por ejemplo zod — nunca confíe en un payload crudo de API), ningún fallback silencioso ni valores predeterminados hardcodeados para datos obligatorios, ningún singleton de nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y todas las puertas de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplican.

## Principios Core

1. **`useEffect` sirve para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento al cambiar props (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que recurre son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no de forma preventiva.
4. **Nunca renderice HTML no sanitario**; permita solo esquemas de URL en una allowlist; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simulación en la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de enfoque y rutas del teclado son parte de "hecho".

## Tabla de Referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, clausuras estáticas, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Representando contenido del usuario, manejando tokens/sesiones/vars de entorno, definiendo CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviar (la lista de verificación de juicio `/ship` + ejecución `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repo + las puertas tsc/eslint/prettier/knip/audit que esta skill asume. Coloque a la raíz de su repo **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Componentes de Servidor, transmisión | la skill **`vercel-react-best-practices`** *(vendoriada de Vercel — mantenida en su lugar para que las actualizaciones upstream continúen fluyendo; 75 archivos de reglas bajo su carpeta `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs de componentes flexibles | la skill **`vercel-composition-patterns`** *(vendoriada)* |
| **Animación** — API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendoriada)* |
| **Revisión de Accesibilidad/UX** — lista de verificación de Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendoriada)* |

**Por qué cuatro están referenciadas, no incorporadas.** Esas skills están **vendoriadas** — mantenidas byte-identicas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, así que instalar esta una las instala), y esta skill es el punto de entrada único que enruta hacia ellas.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputelo durante el renderizado.
- ❌ `useEffect` para restablecer estado al cambiar props → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrable.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no saneado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permita solo esquemas en allowlist — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código del navegador (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de instantánea como aserción primaria.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario saneado; URLs con allowlist de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta del teclado y enfoque manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un envoltorio/prop/contexto que no sirve a ninguna necesidad presente se elimina
