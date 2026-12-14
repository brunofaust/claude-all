---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

El equivalente en frontend al `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El estándar es el componente más simple que satisfaga el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; los objetivos allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: omita lo que no se le pidió (nómbrelo en una línea) → reutilice un componente, hook o patrón de la casa ya existente en el repositorio (un componente de la casa gana a un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un paquete por unas pocas líneas. Correcciones de errores: haga grep en todos los llamadores y corrija la causa raíz una vez en el componente o hook compartido. La eliminación gana a la adición; ningún prop o variante "para después"; el código movido conserva sus estados de validación, error y carga. Nunca corte validación en límites de confianza, seguridad o accesibilidad. Termine toda respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto sobresalen el minimalismo**: esquemas validados en tiempo de ejecución en todo límite (el equivalente en frontend a Pydantic, por ejemplo zod — nunca confíe en un payload crudo de API), ningún fallback silencioso ni valores predeterminados hardcodeados para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y todo gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no reset-on-prop-change (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que alcanza es un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memorice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no de forma preventiva.
4. **Nunca renderice HTML no saneado**; permita solo esquemas en cada URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe comportamiento, no implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y rutas de teclado forman parte de "hecho".

## Tabla de referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas de RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume en ejecución. Copie a la raíz de su repositorio **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del bundle, obtención de datos, Componentes de Servidor, transmisión | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs de componentes flexibles | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro son referenciadas, no duplicadas.** Estas habilidades son **vendidas** — mantenidas byte-identicas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, así que instalar esta una las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputelo durante la representación.
- ❌ `useEffect` para reiniciar estado al cambiar prop → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrable.
- ❌ Alcanzando estado global/contexto antes de intentar local + elevar.
- ❌ Blanket `useMemo`/`useCallback`/`memo` "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no saneado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (permita solo el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código de cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de instantánea como aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido del usuario saneado; URLs con esquema permitido; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
