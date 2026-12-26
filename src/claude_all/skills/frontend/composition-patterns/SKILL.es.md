---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Usa al refactorizar la proliferación de props booleanas o al diseñar componentes compuestos, render props, proveedores de contexto o API reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición de React

Patrones de composición para construir componentes de React flexibles y mantenibles. Evite
la proliferación de props booleanas usando componentes compuestos, elevando el estado y
componiendo internos. Estos patrones hacen que las bases de código sean más fáciles para humanos
y agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulte estas directrices cuando:

- Refactorizar componentes con muchas props booleanas
- Construir bibliotecas de componentes reutilizables
- Diseñar APIs flexibles de componentes
- Revisar la arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| -------- | ------------------------ | ------- | ---------------- |
| 1        | Arquitectura de Componentes | ALTO    | `architecture-` |
| 2        | Gestión de Estado        | MEDIO   | `state-`        |
| 3        | Patrones de Implementación | MEDIO   | `patterns-`     |
| 4        | APIs de React 19         | MEDIO   | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componentes (ALTO)

- `architecture-avoid-boolean-props` - No agregue props booleanas para personalizar
  el comportamiento; use composición
- `architecture-compound-components` - Estructura componentes complejos con contexto
  compartido

### 2. Gestión de Estado (MEDIO)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo
  se gestiona el estado
- `state-context-interface` - Defina una interfaz genérica con estado, acciones, meta
  para inyección de dependencias
- `state-lift-state` - Mueva el estado a componentes proveedor para acceso entre hermanos

### 3. Patrones de Implementación (MEDIO)

- `patterns-explicit-variants` - Cree componentes de variantes explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Use hijos para composición en lugar de
  props renderX

### 4. APIs de React 19 (MEDIO)

> **⚠️ Solo React 19+.** Salte esta sección si usa React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo Usar

Lea archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de regla contiene:

- Breve explicación de por qué es importante
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
