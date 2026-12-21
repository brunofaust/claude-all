---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Usa al refactorizar la proliferación de props booleanas o al diseñar componentes compuestos, render props, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición React

Patrones de composición para crear componentes React flexibles y mantenibles. Evita
la proliferación de props booleanas usando componentes compuestos, elevando el estado y
componiendo internos. Estos patrones hacen que las bases de código sean más fáciles tanto
para humanos como para agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulta estas directrices cuando:

- Refactorizar componentes con muchas props booleanas
- Crear bibliotecas de componentes reutilizables
- Diseñar APIs de componentes flexibles
- Revisar la arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| -------- | ----------------------- | ------ | --------------- |
| 1        | Arquitectura de Componentes | ALTO   | `architecture-` |
| 2        | Gestión de Estado       | MEDIO  | `state-`        |
| 3        | Patrones de Implementación | MEDIO  | `patterns-`     |
| 4        | APIs de React 19        | MEDIO  | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componentes (ALTO)

- `architecture-avoid-boolean-props` - No agregues props booleanas para personalizar
  el comportamiento; usa composición
- `architecture-compound-components` - Estructura componentes complejos con contexto
  compartido

### 2. Gestión de Estado (MEDIO)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo
  se gestiona el estado
- `state-context-interface` - Define una interfaz genérica con estado, acciones, meta
  para inyección de dependencias
- `state-lift-state` - Mueve el estado a componentes proveedores para acceso entre hermanos

### 3. Patrones de Implementación (MEDIO)

- `patterns-explicit-variants` - Crea componentes variantes explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Usa hijos para composición en lugar de
  props renderX

### 4. APIs de React 19 (MEDIO)

> **⚠️ Solo React 19+.** Omite esta sección si usas React 18 o anterior.

- `react19-no-forwardref` - No uses `forwardRef`; usa `use()` en lugar de `useContext()`

## Cómo Usar

Lee los archivos individuales de reglas para explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de regla contiene:

- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
