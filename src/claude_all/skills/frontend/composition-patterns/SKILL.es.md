---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Use cuando refactorice la proliferación de props booleanas o diseñe componentes compuestos, render props, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición de React

Patrones de composición para construir componentes React flexibles y mantenibles. Evite la proliferación de props booleanas usando componentes compuestos, elevando el estado y componiendo internos. Estos patrones hacen que las bases de código sean más fáciles tanto para humanos como para agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulte estas directrices cuando:

- Refactorizar componentes con muchas props booleanas
- Construir bibliotecas de componentes reutilizables
- Diseñar APIs flexibles de componentes
- Revisar arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| --------- | ------------------------ | ------- | ---------------- |
| 1         | Arquitectura de Componentes | ALTA    | `architecture-` |
| 2         | Gestión de Estado        | MEDIA   | `state-`        |
| 3         | Patrones de Implementación | MEDIA   | `patterns-`     |
| 4         | APIs de React 19         | MEDIA   | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componentes (ALTA)

- `architecture-avoid-boolean-props` - No agregue props booleanas para personalizar el comportamiento; use composición
- `architecture-compound-components` - Estructura componentes complejos con contexto compartido

### 2. Gestión de Estado (MEDIA)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo se gestiona el estado
- `state-context-interface` - Defina una interfaz genérica con estado, acciones y meta para inyección de dependencias
- `state-lift-state` - Mueva el estado a componentes proveedores para acceso entre hermanos

### 3. Patrones de Implementación (MEDIA)

- `patterns-explicit-variants` - Cree componentes de variantes explícitas en lugar de modos booleanos
- `patterns-children-over-render-props` - Use niños para composición en lugar de props renderX

### 4. APIs de React 19 (MEDIA)

> **⚠️ Solo React 19+.** Omita esta sección si usa React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo Usar

Lea los archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de regla contiene:

- Explicación breve de por qué es importante
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Completo Compilado

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
