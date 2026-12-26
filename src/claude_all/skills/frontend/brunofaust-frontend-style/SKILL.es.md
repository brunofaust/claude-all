---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensada)

La contraparte de frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: omita lo que no se preguntó (nómbrelo en una línea) → reutilice un componente, hook o patrón de la casa ya en el repo (un componente de la casa supera un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un paquete para unas pocas líneas. Correcciones de errores: haga grep en todos los llamadores y corrija la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ningún prop o variante "para después"; el código movido conserva sus estados de validación, error y carga. Nunca recorte la validación en límites de confianza, seguridad o accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente de frontend a Pydantic, por ejemplo, zod — nunca confíe en una carga de API sin procesar), ningún fallback silencioso ni valores predeterminados hardcoded para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento ante cambio de prop (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que alcanza son un error.
2. **El estado vive en el nivel más bajo que funcione** — local → elevar → URL → estado del servidor → contexto → global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorice por defecto** (compiler de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no de forma preventiva.
4. **Nunca renderice HTML no desinfectado**; permita en una lista de permitidos cada URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en la capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, etiquetas reales, gestión del foco y rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si está… | Lea |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, cláusulas obsoletas, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo modificado antes de enviar (la lista de verificación de juicio `/done` + `/done-pr` ejecutada) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repo + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están en ejecución. Copie a la raíz de su repo **y cámbiele el nombre a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componente | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — API de Transición de Visualización, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de accesibilidad/UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro son referenciadas, no incorporadas.** Esas habilidades son **vendidas** — mantenidas idénticas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto con esta habilidad (declaradas en `claude-all.json`, entonces instalar esta una las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputelo durante el renderizado.
- ❌ `useEffect` para restablecer estado ante cambio de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrada.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no desinfectado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos de usuario (permita el esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funcione; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido de usuario desinfectado; URLs en lista de permitidos de esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
