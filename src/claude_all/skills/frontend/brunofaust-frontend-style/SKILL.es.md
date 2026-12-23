---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

El equivalente frontend de `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor predeterminado es el componente más simple que satisface el requisito ACTUAL — sin abstracción especulativa, sin ceremonia de prop-drilling, sin envoltura que solo reenvíe.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md) (el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumera cada lugar que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma la primera opción que funcione completamente: omite lo que no se preguntó (nómbralo en una línea) → reutiliza un componente, hook o patrón interno ya en el repositorio (un componente interno vence a un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el código mínimo nuevo. Nunca agregues un paquete para unas pocas líneas. Correcciones de errores: grep a cada llamador y corrige la causa raíz una vez en el componente o hook compartido. La eliminación vence a la adición; sin props o variantes "para después"; el código movido mantiene sus estados de validación, error y carga. Nunca cortes la validación en límites de confianza, seguridad o accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente frontend de Pydantic, p. ej. zod — nunca confíes en un payload de API crudo), sin fallbacks silenciosos ni valores predeterminados hardcodeados para datos requeridos, ningún singleton a nivel de módulo que mantenga estado por usuario o por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecer al cambiar props (usa `key={id}`), no "ejecutar al montar". La mayoría de los efectos que buscas son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto → global. Recurrir al estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no de forma preventiva.
4. **Nunca renderices HTML no sanitizado**; lista de permitidos por esquema cada URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en la capa de red (MSW), sin pruebas de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, manejo de foco y rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref como prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas de RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, insertando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + ejecución de `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado con higiene de repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están ejecutando. Copialo en la raíz de tu repositorio **y renómbralo como `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, transmisión | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas en su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad/UX** — lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no incorporadas.** Esas habilidades son **vendidas** — mantenidas byte-identicas al upstream para que `scripts/vendor_sync.py` pueda obtener mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, así que instalar esta una las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputo durante la renderización.
- ❌ `useEffect` para restablecer estado al cambiar props → `key={id}`.
- ❌ Índice de array como `key` para una lista reordenable/filtrable.
- ❌ Recurrir a estado global/contexto antes de intentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizado "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (permite el esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs permitidas por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un envoltorio/prop/contexto que no sirve a ninguna necesidad presente se elimina
