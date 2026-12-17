---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (resumida)

La contraparte frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor por defecto es el componente más simple que satisface el REQUISITO ACTUAL
— sin abstracción especulativa, sin ceremonia de prop-drilling, sin un wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, enumera todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma
la primera opción que funcione completamente: salta lo que no se pidió (nómbralo en una línea) → reutiliza un componente,
hook o patrón de la casa ya en el repositorio (un componente de la casa gana a un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca añadas un
paquete para unas cuantas líneas. Corrección de bugs: haz grep en todos los llamadores y corrige la causa raíz una vez en el
componente o hook compartido. Eliminar gana a añadir; ningún prop o versión "para después"; el código movido mantiene sus
estados de validación, error y carga. Nunca cortes la validación en límites de confianza, seguridad o
accesibilidad. Termina cada respuesta con una línea sobre qué se omitió o quedó sin revisar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente
frontend de Pydantic, por ejemplo zod — nunca confíes en un payload de API sin procesar), ningún fallback silencioso ni
valores predeterminados codificados para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o
por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios esenciales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   restablecimiento en cambio de prop (usa `key={id}`), no "ejecutar al montar". La mayoría de los efectos que buscas son un bug.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto →
   global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no de antemano.
4. **Nunca renderices HTML sin sanitizar**; permite-lista de esquema en cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en
   la capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, manejo de foco y
   rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes & hooks — `useEffect`, ubicación del estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido de usuario, manejando tokens/sesiones/variables de entorno, estableciendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditeando un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` ejecutado) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume en ejecución. Cópialo en la raíz de tu repositorio **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs de componentes flexibles | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no incorporadas.** Estas habilidades son **vendidas** — mantenidas byte-igual al
upstream para que `scripts/vendor_sync.py` pueda obtener mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta
instala ellas), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputo durante la representación.
- ❌ `useEffect` para restablecer estado en cambio de prop → `key={id}`.
- ❌ Índice de array como `key` para una lista reordenable/filtrable.
- ❌ Recurrir al estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` genérico "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos de usuario (permite-lista del esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del navegador (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido de usuario sanitizado; URLs permite-listadas; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
