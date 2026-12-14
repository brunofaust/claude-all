---
name: vercel-composition-patterns
description: "Patrones de composición en React que escalan. Úselo al refactorizar la proliferación de props booleanas o al diseñar componentes compuestos, render props, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de composición en React

Patrones de composición para construir componentes React flexibles y fáciles de mantener. Evite
la proliferación de props booleanas mediante el uso de componentes compuestos, elevando el estado y
componiendo los internos. Estos patrones facilitan el trabajo de humanos y
agentes de IA en bases de código a medida que crecen.

## Cuándo aplicar

Consulte estas directrices cuando:

- Refactorice componentes con muchas props booleanas
- Construya bibliotecas de componentes reutilizables
- Diseñe APIs de componentes flexibles
- Revise la arquitectura de componentes
- Trabaje con componentes compuestos o proveedores de contexto

## Categorías de reglas por prioridad

| Prioridad | Categoría                  | Impacto  | Prefijo         |
| --------- | -------------------------- | -------- | --------------- |
| 1         | Arquitectura de componentes | HIGH     | `architecture-` |
| 2         | Gestión de estado           | MEDIUM   | `state-`        |
| 3         | Patrones de implementación | MEDIUM   | `patterns-`     |
| 4         | APIs de React 19            | MEDIUM   | `react19-`      |

## Referencia rápida

### 1. Arquitectura de componentes (HIGH)

- `architecture-avoid-boolean-props` - No añada props booleanas para personalizar
  el comportamiento; use composición
- `architecture-compound-components` - Estructure componentes complejos con
  contexto compartido

### 2. Gestión de estado (MEDIUM)

- `state-decouple-implementation` - El proveedor es el único lugar que sabe cómo
  se gestiona el estado
- `state-context-interface` - Defina una interfaz genérica con estado, acciones, metadatos
  para inyección de dependencias
- `state-lift-state` - Mueva el estado a componentes proveedores para acceso entre hermanos

### 3. Patrones de implementación (MEDIUM)

- `patterns-explicit-variants` - Cree componentes de variante explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Use children para composición en lugar
  de props renderX

### 4. APIs de React 19 (MEDIUM)

> **⚠️ Solo React 19+.** Omita esta sección si utiliza React 18 o anterior.

- `react19-no-forwardref` - No use `forwardRef`; use `use()` en lugar de `useContext()`

## Cómo usar

Lea los archivos de reglas individuales para obtener explicaciones detalladas y ejemplos de código:

```
rules/architecture-avoid-boolean-props.md
rules/state-context-interface.md
```

Cada archivo de reglas contiene:

- Breve explicación de por qué importa
- Ejemplo de código incorrecto con explicación
- Ejemplo de código correcto con explicación
- Contexto adicional y referencias

## Documento completo compilado

Para obtener la guía completa con todas las reglas expandidas: `AGENTS.md`
