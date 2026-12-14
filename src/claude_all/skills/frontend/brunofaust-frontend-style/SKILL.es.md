---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (resumido)

El contraparte frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El estándar es el componente más simple que satisface el requisito ACTUAL
— ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; el objetivo allí se traduce directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, lista todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma
la primera opción que funcione completamente: salta lo que no se preguntó (nómbralo en una línea) → reutiliza un componente,
hook o patrón de la casa ya en el repo (un componente de la casa vence un widget nativo) → la plataforma/navegador o framework →
una dependencia instalada → el mínimo de código nuevo. Nunca agregues un paquete para unas cuantas líneas. Corrección de errores:
grep en todos los llamadores y corrige la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; ninguna
prop o variante "para después"; el código movido mantiene sus estados de validación, error y carga. Nunca cortes validación
en fronteras de confianza, seguridad o accesibilidad. Termina cada respuesta con una línea sobre lo que se saltó o dejó
sin revisar.

**Las reglas del proyecto sobrescriben el minimalismo**: esquemas validados en tiempo de ejecución en toda frontera (el equivalente
frontend a Pydantic, p. ej. zod — nunca confíes en un payload de API crudo), ningún respaldo silencioso o valores predeterminados
hardcoded para datos requeridos, ningún singleton a nivel de módulo que mantenga estado por-usuario o por-inquilino
(una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas,
`prek.toml.example`) siempre se aplica.

## Principios Core

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (usa `key={id}`), no "ejecutar en el montaje". La mayoría de los efectos que alcanzas son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto →
   global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no de forma preventiva.
4. **Nunca renderices HTML no sanitizado**; allowlist de esquema cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simulación en
   la capa de red (MSW), ninguna prueba de instantánea.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de enfoque,
   y rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Representando contenido de usuario, manejando tokens/sesiones/variables de entorno, definiendo un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta la higiene del repo + las puertas tsc/eslint/prettier/knip/audit que esta skill asume que están corriendo. Copialo a la raíz de tu repo **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del paquete, obtención de datos, Componentes de Servidor, transmisión | la skill **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componente | la skill **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — View Transition API, `<ViewTransition>`, `addTransitionType`, integración Next.js | la skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no dobladas.** Esas skills están **vendidas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Permanecen instaladas al lado de esta skill (declaradas en `claude-all.json`, entonces instalar esta
instala ellas), y esta skill es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → calcular durante el renderizado.
- ❌ `useEffect` para restablecer estado al cambiar una prop → `key={id}`.
- ❌ Índice de array `index` como `key` para una lista reordenable/filtrable.
- ❌ Alcanzando el contexto/estado global antes de probar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` general "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (allowlist del esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por framework en código de cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de etiqueta/rol; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de instantánea como aserción primaria.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de Finalizar un Componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables, basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido de usuario sanitizado; URLs allowlistadas; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y enfoque manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no instantáneas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
