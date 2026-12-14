---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

La contraparte frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES del trabajo profundo en esa área.

**Minimalismo se aplica aquí también.** El estándar es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; los objetivos allí se traducen directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumera todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma la primera opción que funcione completamente: omite lo que no se preguntó (nómbralo en una línea) → reutiliza un componente, hook o patrón de la casa ya en el repo (un componente de la casa gana a un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregues un paquete para unas pocas líneas. Correcciones de errores: grep en todos los llamadores y corrige la causa raíz una vez en el componente o hook compartido. Eliminación supera a adición; ningún "para después" props o variantes; código movido mantiene sus estados de validación, error y carga. Nunca cortes validación en límites de confianza, seguridad o accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Reglas del proyecto sobrescriben minimalismo**: esquemas validados en tiempo de ejecución en todos los límites (el equivalente frontend de Pydantic, p. ej. zod — nunca confíes en un payload de API crudo), ningún fallback silencioso o valores default hardcodeados para datos requeridos, ningún singleton a nivel de módulo manteniendo estado por usuario o por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y todo gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre aplica.

## Principios Fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no reset-on-prop-change (usa `key={id}`), no "ejecutar en mount". La mayoría de los efectos que alcanzas son un bug.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Alcanzar estado global primero es el error arquitectónico más común.
3. **No memozices por defecto** (compilador React 19). Alcanzá `useMemo`/`useCallback`/`memo` cuando un profiler muestre un costo real, no preventivamente.
4. **Nunca renderices HTML no sanetizado**; permite solo esquemas de URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Prueba comportamiento, no implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en la capa de red (MSW), ninguna prueba de snapshot.
6. **Accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y caminos de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + ejecución `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado cableando higiene de repo + los gates tsc/eslint/prettier/knip/audit que esta habilidad asume están en ejecución. Copialo a la raíz de tu repo **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la **habilidad `vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs de componentes flexibles | la **habilidad `vercel-composition-patterns`** *(vendida)* |
| **Animación** — API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración Next.js | la **habilidad `vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — lista de verificación de Directrices de Interfaz Web | la **habilidad `web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no dobladas.** Estas habilidades son **vendidas** — mantenidas idénticas al upstream para que `scripts/vendor_sync.py` pueda obtener mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta una las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO Hacer

- ❌ `useEffect` para calcular estado derivado → calcular durante renderización.
- ❌ `useEffect` para resetear estado en cambio de prop → `key={id}`.
- ❌ Índice de array como `key` para una lista reordenable/filtrable.
- ❌ Alcanzando contexto/estado global antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` genérico "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en cualquier cosa no sanetizada por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (permitir solo el esquema — bloquear `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefixada por el framework en código cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta de rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como la aserción primaria.
- ❌ Un `<div onClick>` donde un `<button>` pertenece.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables y basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanetizado; URLs permitidos por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; camino de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
