---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

La contraparte frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL
— sin abstracción especulativa, sin ceremonia de prop-drilling, sin un envoltorio que solo reenvíe.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, accesorios, configuración, exportaciones. Luego tome
la primera opción que funcione completamente: omita lo que no se preguntó (nómbrelo en una línea) → reutilice un componente,
gancho o patrón de la casa ya presente en el repositorio (un componente de la casa gana a un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un
paquete para unas pocas líneas. Correcciones de errores: haga grep en todos los llamadores y corrija la causa raíz una vez en el
componente o gancho compartido. Borrar gana a agregar; ninguna prop o variante "para después"; el código movido conserva
sus estados de validación, error y carga. Nunca corte la validación en límites de confianza, seguridad o
accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente
frontend de Pydantic, por ejemplo zod — nunca confíe en un payload de API crudo), ningún fallback silencioso o
valor predeterminado fijo para datos obligatorios, ningún singleton de nivel de módulo que mantenga estado por usuario o
por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y toda puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que se recurre son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto →
   global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML sin sanitizar**; use una lista de permitidos de esquema en cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en
   la capa de red (MSW), sin pruebas de instantánea.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, etiquetas reales, gestión de foco y
   rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (el checklist de juicio `/ship` + ejecución `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de referencia de hook — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta skill asume que están en ejecución. Cópielo a la raíz de su repositorio **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la skill **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de regla bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componente | la skill **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — el checklist Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no duplicadas.** Esas skills son **vendidas** — mantenidas idénticas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, así que instalar esta una
las instala), y esta skill es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cálculo durante la renderización.
- ❌ `useEffect` para restablecer estado al cambiar una prop → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrada.
- ❌ Recurrir a contexto/estado global antes de probar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (lista de permitidos del esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefixada por el framework en código de cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de instantánea como la aserción principal.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs con lista de permitidos de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un envoltorio/prop/contexto que no sirve a ninguna necesidad presente se elimina
