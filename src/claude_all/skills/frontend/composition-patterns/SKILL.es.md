---
name: vercel-composition-patterns
description: "Patrones de composición React que escalan. Usar al refactorizar sprawl de props booleanas o diseñar compound components, render props, context providers o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición React

Patrones de composición para construir componentes React flexibles y mantenibles. Evite
proliferación de props booleanas usando compound components, elevando estado, y
componiendo internos. Estos patrones hacen codebases más fáciles para humanos y
agentes de IA para trabajar conforme escalan.

## Cuándo Aplicar

Referencie estas guías cuando:

- Refactorizando componentes con muchas props booleanas
- Construyendo bibliotecas de componentes reutilizables
- Diseñando APIs de componente flexibles
- Revisando arquitectura de componente
- Trabajando con compound components o context providers

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| ---------- | ----------------------- | ------ | --------------- |
| 1          | Arquitectura de Componente  | ALTO   | `architecture-` |
| 2          | Manejo de Estado        | MEDIO  | `state-`        |
| 3          | Patrones de Implementación | MEDIO  | `patterns-`     |
| 4          | APIs React 19           | MEDIO  | `react19-`      |

## Referencia Rápida

### 1. Arquitectura de Componente (ALTO)

- `architecture-avoid-boolean-props` - No agregue props booleanas para personalizar
  comportamiento; use composición
- `architecture-compound-components` - Estructure componentes complejos con contexto
  compartido

### 2. Manejo de Estado (MEDIO)

- `state-decouple-implementation` - El Provider es el único lugar que sabe cómo
  se maneja el estado
- `state-context-interface` - Defina interfaz genérica con estado, acciones, meta
  para inyección de dependencia
- `state-lift-state` - Mueva estado a componentes provider para acceso entre hermanos

### 3. Patrones de Implementación (MEDIO)

- `patterns-explicit-variants` - Cree componentes de variante explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composición en lugar
  de renderX props

### 4. APIs React 19 (MEDIO)

> **⚠️ Solo React 19+.** Omita esta sección si usa React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo Usar

Lea archivos de regla individuales para explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de regla contiene:

- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento Compilado Completo

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
