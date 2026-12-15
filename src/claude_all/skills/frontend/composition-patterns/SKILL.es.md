---
name: vercel-composition-patterns
description: "Patrones de composición en React que escalan. Úsalos al refactorizar la proliferación de props booleanas o al diseñar componentes compuestos, render props, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de composición en React

Patrones de composición para construir componentes React flexibles y fáciles de mantener. Evita
la proliferación de props booleanas usando componentes compuestos, elevando el estado y
componiendo internos. Estos patrones hacen que las bases de código sean más fáciles tanto para humanos como para
agentes de IA a medida que escalan.

## Cuándo aplicar

Consulta estas directrices cuando:

- Refactorizas componentes con muchas props booleanas
- Construyes bibliotecas de componentes reutilizables
- Diseñas APIs flexibles de componentes
- Revisas la arquitectura de componentes
- Trabajas con componentes compuestos o proveedores de contexto

## Categorías de reglas por prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| -------- | ----------------------- | ------ | --------------- |
| 1        | Arquitectura de componentes  | HIGH   | `architecture-` |
| 2        | Gestión de estado        | MEDIUM | `state-`        |
| 3        | Patrones de implementación | MEDIUM | `patterns-`     |
| 4        | APIs de React 19           | MEDIUM | `react19-`      |

## Referencia rápida

### 1. Arquitectura de componentes (HIGH)

- `architecture-avoid-boolean-props` - No añadas props booleanas para personalizar
  comportamiento; usa composición
- `architecture-compound-components` - Estructura componentes complejos con contexto
  compartido

### 2. Gestión de estado (MEDIUM)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo se
  gestiona el estado
- `state-context-interface` - Define una interfaz genérica con state, actions, meta
  para inyección de dependencias
- `state-lift-state` - Mueve el estado a componentes proveedores para acceso entre hermanos

### 3. Patrones de implementación (MEDIUM)

- `patterns-explicit-variants` - Crea componentes de variante explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Usa children para composición en lugar de
  props renderX

### 4. APIs de React 19 (MEDIUM)

> **⚠️ Solo React 19+.** Omite esta sección si usas React 18 o anterior.

- `react19-no-forwardref` - No uses `forwardRef`; usa `use()` en lugar de `useContext()`

## Cómo usar

Lee archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de reglas contiene:

- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento compilado completo

Para la guía completa con todas las reglas expandidas: `AGENTS.md`
