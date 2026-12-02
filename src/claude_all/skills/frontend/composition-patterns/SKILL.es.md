---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Úselo al reacondicionar la proliferación de props booleanos o al diseñar componentes compuestos, props de renderización, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición de React

Patrones de composición para construir componentes de React flexibles y mantenibles. Evite
la proliferación de props booleanos usando componentes compuestos, elevando el estado y
componiendo elementos internos. Estos patrones facilitan que las bases de código sean
más fáciles de trabajar tanto para humanos como para agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulte estas directrices cuando:

- Reacondicione componentes con muchos props booleanos
- Construya bibliotecas de componentes reutilizables
- Diseñe APIs flexibles de componentes
- Revise la arquitectura de componentes
- Trabaje con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| -------- | ----------------------- | ------ | --------------- |
| 1        | Arquitectura de Componentes | ALTA   | `architecture-` |
| 2        | Gestión de Estado        | MEDIA  | `state-`        |
| 3        | Patrones de Implementación | MEDIA  | `patterns-`     |
| 4        | APIs de React 19         | MEDIA  | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componentes (ALTA)

- `architecture-avoid-boolean-props` - No agregue props booleanos para personalizar
  el comportamiento; use composición
- `architecture-compound-components` - Estructura componentes complejos con contexto
  compartido

### 2. Gestión de Estado (MEDIA)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo
  se gestiona el estado
- `state-context-interface` - Defina una interfaz genérica con estado, acciones y meta
  para inyección de dependencias
- `state-lift-state` - Mueva el estado a componentes proveedores para acceso de hermanos

### 3. Patrones de Implementación (MEDIA)

- `patterns-explicit-variants` - Cree componentes de variante explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composición en lugar de
  props de renderización

### 4. APIs de React 19 (MEDIA)

> **⚠️ Solo React 19+.** Omita esta sección si usa React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo Usar

Lea los archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de reglas contiene:

- Breve explicación de por qué es importante
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
