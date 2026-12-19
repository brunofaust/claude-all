---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Use cuando refactorice la proliferación de props booleanos o diseñe componentes compuestos, render props, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición React

Patrones de composición para construir componentes React flexibles y mantenibles. Evite la proliferación de props booleanos usando componentes compuestos, elevando estado y componiendo internas. Estos patrones hacen que las bases de código sean más fáciles para humanos y agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulte estas directrices cuando:

- Refactorizar componentes con muchos props booleanos
- Construir bibliotecas de componentes reutilizables
- Diseñar APIs flexibles de componentes
- Revisar arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría | Impacto | Prefijo |
| -------- | ----------------------- | ------ | --------------- |
| 1 | Arquitectura de Componente | ALTO | `architecture-` |
| 2 | Gestión de Estado | MEDIO | `state-` |
| 3 | Patrones de Implementación | MEDIO | `patterns-` |
| 4 | APIs React 19 | MEDIO | `react19-` |

## Referencia Rápida

### 1. Arquitectura de Componente (ALTO)

- `architecture-avoid-boolean-props` - No agregue props booleanos para personalizar comportamiento; use composición
- `architecture-compound-components` - Estructure componentes complejos con contexto compartido

### 2. Gestión de Estado (MEDIO)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo se gestiona el estado
- `state-context-interface` - Defina interfaz genérica con estado, acciones, meta para inyección de dependencia
- `state-lift-state` - Mueva estado a componentes proveedores para acceso entre hermanos

### 3. Patrones de Implementación (MEDIO)

- `patterns-explicit-variants` - Cree componentes variantes explícitos en lugar de modos booleanos
- `patterns-children-over-render-props` - Use hijos para composición en lugar de props de renderización

### 4. APIs React 19 (MEDIO)

> **⚠️ Solo React 19+.** Salte esta sección si usa React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo Usar

Lea archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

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
