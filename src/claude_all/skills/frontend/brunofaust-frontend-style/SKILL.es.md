---
name: brunofaust-frontend-style
description: >-
  Usa antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo de Frontend (condensado)

El equivalente de frontend a `brunofaust-python-style`: **un punto de entrada** para trabajo con React y navegador, con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo se aplica aquí también.** El valor predeterminado es el componente más simple que satisface el REQUISITO ACTUAL — ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, enumera todos los lugares que alcanza el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma la primera opción que funcione completamente: salta lo que no se preguntó (nómbralo en una línea) → reutiliza un componente, hook o patrón de la casa ya en el repo (un componente de la casa supera un widget nativo) → la plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregues un paquete para unas pocas líneas. Correcciones de bugs: haz grep en cada llamador y corrige la causa raíz una vez en el componente o hook compartido. La eliminación supera la adición; ningún prop o variante "para después"; el código movido conserva sus estados de validación, error y carga. Nunca cortes la validación en límites de confianza, seguridad o accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o dejó sin verificar.

**Las reglas del proyecto sobresalen el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente de frontend a Pydantic, por ejemplo, zod — nunca confíes en una carga útil bruta de API), ningún respaldo silencioso o valores predeterminados codificados para datos obligatorios, ningún singleton a nivel de módulo que mantenga estado por usuario o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios Fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no restablecimiento al cambiar props (usa `key={id}`), no "ejecutar al montar". La mayoría de los efectos que buscas son un error.
2. **El estado vive en el nivel más bajo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Buscar estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Usa `useMemo`/`useCallback`/`memo` cuando un profileador muestre un costo real, no de forma preventiva.
4. **Nunca renders HTML no saneado**; permite lista de todas las URL; sesiones en cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en la capa de red (MSW), ninguna prueba de captura.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y rutas de teclado son parte de "hecho".

## Tabla de Referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, cierres estáticos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditoría de un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + ejecución de `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de gancho de referencia — un `prek.toml` completo y comentado con cableado de higiene del repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están en ejecución. Copia a la raíz de tu repositorio **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del paquete, obtención de datos, Componentes de Servidor, transmisión | la habilidad **`vercel-react-best-practices`** *(vendida de Vercel — mantenida en su lugar para que las actualizaciones de upper siguen fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Revisión de Accesibilidad / UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciadas, no duplicadas.** Esas habilidades están **vendidas** — mantenidas idénticas al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente `vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente. Permanecen instaladas junto con esta habilidad (declaradas en `claude-all.json`, así que instalar esta una las instala), y esta habilidad es el único punto de entrada que las enruta.

## Reglas Rápidas — lo que NO hacer

- ❌ `useEffect` para calcular estado derivado → cámbiale durante el render.
- ❌ `useEffect` para restablecer estado al cambiar prop → `key={id}`.
- ❌ Índice de Array como `key` para una lista reordenable/filtrable.
- ❌ Buscando estado de contexto/global antes de probar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` general "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en algo no saneado por DOMPurify.
- ❌ Un `href`/`src` crudo de datos de usuario (permite lista del esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código de cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de captura como aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no esté sincronizando con un sistema externo
- [ ] Estado en el nivel más bajo que funciona; ningún contexto/global prematuro
- [ ] Claves estables basadas en identidad (nunca índice de array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido de usuario saneado; URL permitidas; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no capturas
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
