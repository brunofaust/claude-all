---
name: vercel-composition-patterns
description: "Patrones de composición de React que escalan. Usa al refactorizar proliferación de props booleanos o al diseñar componentes compuestos, props de renderización, proveedores de contexto o APIs reutilizables."
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# Patrones de Composición de React

Patrones de composición para construir componentes de React flexibles y mantenibles. Evita
la proliferación de props booleanos usando componentes compuestos, elevando estado y
componiendo internos. Estos patrones facilitan que las bases de código sean más fáciles para humanos y
agentes de IA a medida que escalan.

## Cuándo Aplicar

Consulta estas directrices cuando:

- Refactorizar componentes con muchos props booleanos
- Construir bibliotecas de componentes reutilizables
- Diseñar APIs de componentes flexibles
- Revisar arquitectura de componentes
- Trabajar con componentes compuestos o proveedores de contexto

## Categorías de Reglas por Prioridad

| Prioridad | Categoría                | Impacto | Prefijo          |
| --------- | ------------------------ | ------- | ---------------- |
| 1         | Arquitectura de Componente | ALTA   | `architecture-`  |
| 2         | Gestión de Estado        | MEDIO   | `state-`         |
| 3         | Patrones de Implementación | MEDIO | `patterns-`      |
| 4         | APIs de React 19         | MEDIO   | `react19-`       |

## Referencia Rápida

### 1. Arquitectura de Componente (ALTA)

- `architecture-avoid-boolean-props` - No agregues props booleanos para personalizar
  comportamiento; usa composición
- `architecture-compound-components` - Estructura componentes complejos con contexto
  compartido

### 2. Gestión de Estado (MEDIO)

- `state-decouple-implementation` - El Proveedor es el único lugar que sabe cómo
  se gestiona el estado
- `state-context-interface` - Define interfaz genérica con estado, acciones, meta
  para inyección de dependencias
- `state-lift-state` - Mueve el estado a componentes proveedor para acceso entre hermanos

### 3. Patrones de Implementación (MEDIO)

- `patterns-explicit-variants` - Crea componentes de variante explícitos en lugar de
  modos booleanos
- `patterns-children-over-render-props` - Usa children para composición en lugar de
  props renderX

### 4. APIs de React 19 (MEDIO)

> **⚠️ Solo React 19+.** Salta esta sección si usas React 18 o anterior.

- `react19-no-forwardref` - No uses `forwardRef`; usa `use()` en lugar de `useContext()`

## Cómo Usar

Lee los archivos de reglas individuales para explicaciones detalladas y ejemplos de código:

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
