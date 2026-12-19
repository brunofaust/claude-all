---
name: web-design-guidelines
description: >-
  Revise el código de la interfaz para cumplir con las Web Interface Guidelines. Use cuando se le pida "review my UI", "check accessibility", "audit design", "review UX", u "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise archivos para cumplir con las Web Interface Guidelines.

## Cómo Funciona

1. Obtén las directrices más recientes de la URL de origen a continuación
1. Lee los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtén directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un argumento de archivo o patrón:

1. Obtén directrices de la URL de origen anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunte al usuario qué archivos revisar.
