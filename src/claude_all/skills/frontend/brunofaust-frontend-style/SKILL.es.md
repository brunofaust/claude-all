---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

El contraparte de frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lea la referencia correspondiente ANTES del trabajo profundo en ese área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.

→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; el objetivo allí se traduce directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumere todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego tome la primera opción que funcione completamente: salte lo que no se preguntó (nómbrelo en una línea) → reutilice un componente, hook o patrón de la casa ya en el repo (un componente de la casa le gana a un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregue un paquete para unas pocas líneas. Correcciones de errores: haga grep en todos los llamadores y corrija la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ningún prop o variante "para después"; el código movido conserva sus estados de validación, error y carga. Nunca recorte la validación en límites de confianza, seguridad o accesibilidad. Termine cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente frontend de Pydantic, p. ej. zod — nunca confíe en un payload de API crudo), ningún respaldo silencioso ni valores predeterminados hardcodeados para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada gate de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento al cambiar props (use `key={id}`), no "ejecutar al montar". La mayoría de los efectos que recurre son un error.
2. **El estado vive en el nivel más bajo que funcione** — local → elevar → URL → estado del servidor → contexto → global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memoice por defecto** (compilador de React 19). Recurra a `useMemo`/`useCallback`/`memo` cuando un profile muestre un costo real, no preventivamente.
4. **Nunca renderice HTML sin sanitizar**; permita URLs por allowlist de esquema; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Pruebe el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simule en la capa de red (MSW), ninguna prueba de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Leer |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, estableciendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + `/ship-pr` se ejecuta) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta higiene de repo + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están en ejecución. Cópielo a la raíz de su repositorio **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones del upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la API de View Transition, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no dobladas.** Esas habilidades están **vendidas** — mantenidas byte-identicas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, así que instalar esta las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas Rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → calcular durante el render.
- ❌ `useEffect` para restablecer estado al cambiar props → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrada.
- ❌ Recurrir al estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (allowlist del esquema — bloquee `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funcione; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs allowlistadas por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
