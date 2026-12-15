---
name: brunofaust-frontend-style
description: >-
  Úsalo antes de editar o frontend o revisarlo cuando haya componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de estilo de frontend (condensada)

El equivalente en frontend de `brunofaust-python-style`: **un único punto de entrada** para el trabajo con React y en el navegador,
con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES del trabajo profundo en esa área.

**El minimalismo también aplica aquí.** El valor por defecto es el componente más sencillo que cumple el requisito ACTUAL
— nada de abstracción especulativa, ceremonia de prop-drilling ni un wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de soluciones (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, enumera todos los lugares a los que llega el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Después usa
la primera opción que funcione por completo: salta lo que no se pidió (dilo en una línea) → reutiliza un componente
de la casa, hook o patrón que ya exista en el repositorio (un componente de la casa vale más que un widget nativo) → la
plataforma/navegador o el framework → una dependencia instalada → el mínimo código nuevo. No agregues
un paquete por unas pocas líneas. Correcciones de errores: busca cada llamador y corrige la causa raíz una vez en el componente
compartido o hook. Borrar vale más que agregar; nada de props o variantes "para después"; el código movido conserva sus
estados de validación, error y carga. No recortes la validación en los límites de confianza, la seguridad ni la
accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o no se verificó.

**Las reglas del proyecto prevalecen sobre el minimalismo**: esquemas validados en tiempo de ejecución en cada límite (el equivalente en frontend
de Pydantic, p. ej. zod — no confíes en un payload crudo de la API), nada de fallbacks silenciosos ni
valores por defecto codificados a mano para datos obligatorios, nada de singletons a nivel de módulo con estado por usuario o
por tenant (una instancia de servidor reutilizada puede filtrar los datos de un tenant a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) se aplica siempre.

## Principios centrales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no para estado derivado, no para
   reiniciar al cambiar una prop (usa `key={id}`), no para "ejecutar al montar". La mayoría de los effects que buscas son un error.
2. **El estado vive en el nivel más bajo que funcione** — local → elevar → URL → estado del servidor → contexto →
   global. Buscar primero el estado global es el error arquitectónico más común.
3. **No memoices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   profiler muestre un costo real, no de forma preventiva.
4. **No renderices HTML sin sanitizar**; aplica allowlist de esquema a cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca en `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, mock en
   la capa de red (MSW), nada de pruebas de snapshot.
6. **La accesibilidad no es una pasada posterior** — elementos semánticos, etiquetas reales, gestión del foco y
   rutas de teclado son parte de "terminado".

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación del estado, estado derivado, stale closures, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consultas de RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido de usuario, manejando tokens/sesiones/variables de entorno, configurando una CSP, incrustando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditando un archivo cambiado antes de enviar (la checklist de juicio que ejecutan `/ship` + `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de hook de referencia — un `prek.toml` completo y comentado que conecta la higiene del repo + las puertas tsc/eslint/prettier/knip/audit que esta skill supone en ejecución. Cópialo a la raíz de tu repo **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memoización, tamaño del bundle, obtención de datos, Server Components, streaming | la skill **`vercel-react-best-practices`** *(vendored desde Vercel — se mantiene en su lugar para que las actualizaciones upstream sigan llegando; 75 archivos de reglas en su `rules/`)* |
| **Composición** — componentes compuestos, render props, proveedores de contexto, APIs de componentes flexibles | la skill **`vercel-composition-patterns`** *(vendored)* |
| **Animación** — la View Transition API, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisión de accesibilidad / UX** — la checklist Web Interface Guidelines | la skill **`web-design-guidelines`** *(vendored)* |

**Por qué se referencian cuatro y no se incorporan.** Esas skills son **vendored** — se mantienen byte a byte idénticas
al upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí los bifurcaría permanentemente.
Permanecen instaladas junto a esta skill (declaradas en `claude-all.json`, así que instalar esta instala
las demás), y esta skill es el único punto de entrada que enruta hacia ellas.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → calcúlalo durante el render.
- ❌ `useEffect` para reiniciar el estado al cambiar una prop → `key={id}`.
- ❌ `index` del array como `key` para una lista reordenable/filtrable.
- ❌ Buscar contexto/estado global antes de intentar estado local + elevación.
- ❌ `useMemo`/`useCallback`/`memo` genéricos "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` sobre cualquier cosa que no haya sanitizado DOMPurify.
- ❌ Un `href`/`src` crudo desde datos de usuario (aplica allowlist al esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno sin el prefijo del framework en el código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando una consulta por rol/etiqueta funciona; `fireEvent` cuando `userEvent` funciona.
- ❌ Pruebas de snapshot como aserción principal.
- ❌ Un `<div onClick>` donde corresponde un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funcione; nada de contexto/global prematuro
- [ ] `key`s estables, basadas en identidad (nunca índice del array en listas dinámicas)
- [ ] Nada de memoización sin un motivo medido
- [ ] Contenido de usuario sanitizado; URLs con allowlist de esquema; ningún token en el almacenamiento web
- [ ] Elementos semánticos + etiquetas; ruta de teclado y foco atendidos
- [ ] Pruebas que afirman comportamiento (consultas por rol, `userEvent`, MSW) — nada de snapshots
- [ ] Nada de abstracción especulativa — un wrapper/prop/contexto sin necesidad presente se elimina
