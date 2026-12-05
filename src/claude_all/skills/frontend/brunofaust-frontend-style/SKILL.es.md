---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

El equivalente en frontend a `brunofaust-python-style`: **un punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL
— ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, accesorios, configuración, exportaciones. Luego tome
la primera opción que funcione completamente: omita lo que no se preguntó (nómbralo en una línea) → reutilice un
componente, hook o patrón de la casa ya en el repo (un componente de la casa supera a un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el código mínimo nuevo. Nunca agregue un
paquete por unas pocas líneas. Correcciones de errores: busque en cada llamador y corrija la causa raíz una vez en el
componente o hook compartido. La eliminación supera a la adición; ningún "para después" props o variantes; el código movido conserva su
validación, error y estados de carga. Nunca corte la validación en límites de confianza, seguridad o
accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente
frontend a Pydantic, ej. zod — nunca confíe en una carga útil de API sin procesar), ningún valor predeterminado hardcoded para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o
por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   restablecimiento-en-cambio-de-prop (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que recurre son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto →
   global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no preventivamente.
4. **Nunca renderice HTML no desinfectado**; permita-esquema cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en
   la capa de red (MSW), ninguna prueba de captura.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y
   rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/vars de entorno, configurando CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviar (la lista de verificación de juicio `/ship` + ejecución `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repo + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están ejecutando. Copíelo a la raíz de su repo **y renómbrelo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Server Components, streaming | la habilidad **`vercel-react-best-practices`** *(vendoriada de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendoriada)* |
| **Animación** — la API de View Transition, `<ViewTransition>`, `addTransitionType`, integración Next.js | la habilidad **`vercel-react-view-transitions`** *(vendoriada)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Web Interface Guidelines | la habilidad **`web-design-guidelines`** *(vendoriada)* |

**Por qué cuatro están referenciadas, no incorporadas.** Esas habilidades están **vendoriadas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda obtener mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta
una las instala), y esta habilidad es el punto de entrada único que las enruta.

## Reglas Rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → cámbielo durante la renderización.
- ❌ `useEffect` para restablecer estado en cambio de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrada.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizado "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no desinfectado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permita el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de papel/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de captura como la aserción principal.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido del usuario desinfectado; URLs permitidas por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de papel, `userEvent`, MSW) — no capturas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
