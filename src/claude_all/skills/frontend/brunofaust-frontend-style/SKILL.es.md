---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que involucren componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo de Frontend (condensada)

La contraparte de frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y el navegador, con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; los objetivos allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumera todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma la primera opción que funcione completamente: omite lo que no se preguntó (nómbralo en una línea) → reutiliza un componente, hook o patrón de la casa ya en el repo (un componente de la casa supera un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregues un paquete para unas pocas líneas. Correcciones de errores: haz grep en cada llamador y corrige la causa raíz una vez en el componente o hook compartido. La eliminación supera a la adición; ningún prop "para después" ni variantes; el código movido conserva sus estados de validación, error y carga. Nunca elimines validación en los límites de confianza, seguridad o accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente del frontend a Pydantic, por ejemplo, zod — nunca confíes en una carga útil de API sin procesar), ningún fallback silencioso ni valores predeterminados hardcodeados para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento al cambiar props (usa `key={id}`), no "ejecutar al montar". La mayoría de los efectos que buscas son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado del servidor → contexto → global. Buscar estado global primero es el error arquitectónico más común.
3. **No memoices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un profileur muestre un costo real, no de manera preventiva.
4. **Nunca renderices HTML no sanitizado**; permite solo esquemas en cada URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en la capa de red (MSW), ninguna prueba de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y rutas de teclado son parte de "hecho".

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo modificado antes de publicar (la lista de verificación de juicio `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta higiene del repositorio + las puertas de calidad tsc/eslint/prettier/knip/audit que esta habilidad asume que están ejecutando. Copia a la raíz de tu repo **y renómbralo como `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del paquete, obtención de datos, Componentes de Servidor, transmisión | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones upstream continúen fluyendo; 75 archivos de reglas bajo su directorio `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — API de Transiciones de Vista, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no dobladas.** Esas habilidades están **vendidas** — mantenidas idénticas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto a esta habilidad (declaradas en `claude-all.json`, así que instalar esta una las instala), y esta habilidad es el único punto de entrada que las dirige.

## Reglas rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → calcular durante el renderizado.
- ❌ `useEffect` para restablecer estado al cambiar props → `key={id}`.
- ❌ Índice de `Array` como `key` para una lista reordenable/filtrable.
- ❌ Buscar estado de contexto/global antes de probar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` general "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no sanitizado por DOMPurify.
- ❌ Un `href`/`src` sin procesar de datos del usuario (permite solo el esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin prefijo de framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como aserción primaria.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] `key`s estables y basados en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memoización sin una razón medida
- [ ] Contenido del usuario sanitizado; URLs permitidas por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
