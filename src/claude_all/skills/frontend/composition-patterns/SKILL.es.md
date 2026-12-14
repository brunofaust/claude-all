---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Usa al refactorizar proliferación de props booleanos o al diseñar componentes compuestos, props de renderización, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición de React

Patrones de composición para construir componentes React flexibles y mantenibles. Evita la proliferación de props booleanos usando componentes compuestos, elevando estado y componiendo internos. Estos patrones hacen que las bases de código sean más fáciles para humanos y agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulta estas directrices cuando:

- Refactorizar componentes con muchos props booleanos
- Construir bibliotecas de componentes reutilizables
- Diseñar APIs flexibles de componentes
- Revisar arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| -------- | ----------------------- | ------ | --------------- |
| 1        | Arquitectura de Componente | ALTA   | `architecture-` |
| 2        | Gestión de Estado | MEDIA | `state-`        |
| 3        | Patrones de Implementación | MEDIA | `patterns-`     |
| 4        | APIs React 19           | MEDIA | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componente (ALTA)

- `architecture-avoid-boolean-props` - No agregues props booleanos para personalizar el comportamiento; usa composición
- `architecture-compound-components` - Estructura componentes complejos con contexto compartido

### 2. Gestión de Estado (MEDIA)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo se gestiona el estado
- `state-context-interface` - Define interfaz genérica con estado, acciones y meta para inyección de dependencias
- `state-lift-state` - Mueve el estado a componentes proveedores para acceso de hermanos

### 3. Patrones de Implementación (MEDIA)

- `patterns-explicit-variants` - Crea componentes de variante explícitos en lugar de modos booleanos
- `patterns-children-over-render-props` - Usa hijos para composición en lugar de props renderX

### 4. APIs React 19 (MEDIA)

> **⚠️ Solo React 19+.** Salta esta sección si usas React 18 o anterior.

- `react19-no-forwardref` - No uses `forwardRef`; usa `use()` en lugar de `useContext()`

## Cómo Usar

Lee archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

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
