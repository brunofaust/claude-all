---
name: brunofaust-frontend-style
description: >-
  Usar antes de ediciones o revisiones de frontend que impliquen componentes React, hooks, estado, pruebas, seguridad del navegador, accesibilidad, rendimiento o animación.
disable-model-invocation: false
user-invocable: true
---

# Guía de Estilo Frontend (condensado)

El equivalente frontend de `brunofaust-python-style`: **un único punto de entrada** para trabajo con React y el navegador,
con cada dimensión en su propia referencia. Lee la referencia correspondiente ANTES de trabajar profundamente en esa área.

**El minimalismo también se aplica aquí.** El valor por defecto es el componente más simple que satisfaga el REQUISITO ACTUAL
— ninguna abstracción especulativa, ninguna ceremonia de prop-drilling, ningún wrapper que solo reenvía.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(el principio es independiente del lenguaje; las formas objetivo allí se traducen directamente a componentes).

**Orden de la solución (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, lista cada lugar al que llega el cambio: llamadores, pruebas, fixtures, configuración, exportaciones. Luego toma
la primera opción que funcione completamente: omite lo que no se preguntó (nómbralo en una línea) → reutiliza un componente,
hook o patrón de la casa ya en el repo (un componente de la casa supera un widget nativo) → la
plataforma/navegador o framework → una dependencia instalada → el mínimo código nuevo. Nunca agregues un
paquete por unas pocas líneas. Correcciones de errores: grep en todos los llamadores y corrige la causa raíz una vez en el
componente o hook compartido. La eliminación supera la adición; ningún "para después" props o variantes; el código movido mantiene
su validación, error y estados de carga. Nunca cortes la validación en fronteras de confianza, seguridad o
accesibilidad. Termina cada respuesta con una línea sobre lo que se omitió o dejó sin revisar.

**Las reglas del proyecto anulan el minimalismo**: esquemas validados en tiempo de ejecución en cada frontera (el equivalente
frontend de Pydantic, por ejemplo zod — nunca confíes en un payload de API crudo), ningún fallback silencioso o
valores predeterminados hardcoded para datos requeridos, ningún singleton a nivel de módulo que mantenga estado por usuario
o por inquilino (una instancia de servidor reutilizada puede filtrar los datos de un inquilino a otro), y cada puerta de calidad (tsc, eslint, pruebas, `prek.toml.example`) siempre se aplica.

## Principios fundamentales

1. **`useEffect` es para sincronizar con un sistema EXTERNO** — no estado derivado, no
   reset-on-prop-change (usa `key={id}`), no "ejecutar al montar". La mayoría de los efectos que alcanzas son un error.
2. **El estado vive en el nivel más bajo que funcione** — local → elevar → URL → estado del servidor → contexto →
   global. Alcanzar el estado global primero es el error arquitectónico más común.
3. **No memorices por defecto** (compilador de React 19). Recurre a `useMemo`/`useCallback`/`memo` cuando un
   perfilador muestre un costo real, no preventivamente.
4. **Nunca renderices HTML no sanitario**; lista de permitidos de esquema cada URL; sesiones en cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Prueba el comportamiento, no la implementación** — `getByRole` primero, `userEvent` sobre `fireEvent`, simula en
   la capa de red (MSW), ninguna prueba de snapshot.
6. **La accesibilidad no es un paso posterior** — elementos semánticos, etiquetas reales, gestión de foco y
   caminos del teclado son parte de "hecho".

## Tabla de referencias

| Si estás… | Lee |
| --- | --- |
| Escribiendo/revisando componentes y hooks — `useEffect`, ubicación de estado, estado derivado, cierres obsoletos, claves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escribiendo pruebas de frontend — prioridad de consulta RTL, `userEvent`, MSW, aserciones asíncronas, `renderHook`, axe, Playwright, cobertura por capa | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando contenido del usuario, manejando tokens/sesiones/variables de entorno, configurando un CSP, incorporando scripts de terceros | [`references/web-security.md`](references/web-security.md) |
| Auditing un archivo modificado antes de enviar (la lista de verificación de juicio `/ship` + ejecución `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuración de referencia del hook — un `prek.toml` completo, comentado, con higiene del repositorio + las puertas tsc/eslint/prettier/knip/audit que esta habilidad asume que están ejecutando. Copia a la raíz de tu repo **y renómbralo a `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Rendimiento** — memorización, tamaño del paquete, obtención de datos, Componentes de Servidor, streaming | la habilidad **`vercel-react-best-practices`** *(vendida desde Vercel — mantenida en su lugar para que las actualizaciones upstream sigan fluyendo; 75 archivos de reglas bajo su `rules/`)* |
| **Composición** — componentes compuestos, props de renderización, proveedores de contexto, APIs flexibles de componentes | la habilidad **`vercel-composition-patterns`** *(vendida)* |
| **Animación** — la API de Transición de Vista, `<ViewTransition>`, `addTransitionType`, integración con Next.js | la habilidad **`vercel-react-view-transitions`** *(vendida)* |
| **Accesibilidad / revisión UX** — la lista de verificación de Directrices de Interfaz Web | la habilidad **`web-design-guidelines`** *(vendida)* |

**Por qué cuatro están referenciados, no doblados.** Esas habilidades son **vendidas** — mantenidas byte-identicas al
upstream para que `scripts/vendor_sync.py` pueda traer mejoras (Vercel actualiza activamente
`vercel-react-best-practices` para nuevas versiones de React). Copiar sus cuerpos aquí las bifurcaría permanentemente.
Se mantienen instaladas junto a esta habilidad (declaradas en `claude-all.json`, entonces instalar esta
instala ellas), y esta habilidad es el único punto de entrada que las enruta.

## Reglas rápidas — qué NO hacer

- ❌ `useEffect` para calcular estado derivado → cómputo durante el renderizado.
- ❌ `useEffect` para restablecer estado al cambiar props → `key={id}`.
- ❌ `index` del array como `key` para una lista reordenable/filtrada.
- ❌ Alcanzar el estado de contexto/global antes de probar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` general "para rendimiento" sin medición.
- ❌ `dangerouslySetInnerHTML` en cualquier cosa no sanitaria por DOMPurify.
- ❌ Un `href`/`src` crudo de datos del usuario (permite el esquema — bloquea `javascript:`/`data:`).
- ❌ Tokens de sesión en `localStorage`/`sessionStorage`.
- ❌ Una variable de entorno no prefijada por el framework en código del cliente (solo `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` cuando funciona una consulta de rol/etiqueta; `fireEvent` cuando funciona `userEvent`.
- ❌ Pruebas de snapshot como la aserción principal.
- ❌ Un `<div onClick>` donde pertenece un `<button>`.

## Antes de finalizar un componente

- [ ] Ningún `useEffect` que no sincronice con un sistema externo
- [ ] Estado en el nivel más bajo que funcione; ningún contexto/global prematuro
- [ ] Claves estables, basadas en identidad (nunca índice del array en listas dinámicas)
- [ ] Ninguna memorización sin una razón medida
- [ ] Contenido del usuario saneado; URLs con lista de permitidos por esquema; ningún token en almacenamiento web
- [ ] Elementos semánticos + etiquetas; camino del teclado y foco manejados
- [ ] Pruebas que afirman comportamiento (consultas de rol, `userEvent`, MSW) — no snapshots
- [ ] Ninguna abstracción especulativa — un wrapper/prop/contexto que no sirve a ninguna necesidad presente se elimina
