---
name: web-design-guidelines
description: >-
  Revisa el código de UI respecto a las Web Interface Guidelines. Úsala cuando se pida "review my UI", "check accessibility", "audit design", "review UX" o "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revisa archivos respecto a las Web Interface Guidelines.

## Cómo funciona

1. Obtén las directrices más recientes desde la URL de origen siguiente
1. Lee los archivos especificados (o pide al usuario los archivos/patrón)
1. Comprueba contra todas las reglas de las directrices obtenidas
1. Muestra los hallazgos en el formato conciso `file:line`

## Fuente de las directrices

Obtén directrices nuevas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Usa WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas y las instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un argumento de archivo o patrón:

1. Obtén las directrices desde la URL de origen anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las directrices obtenidas
1. Muestra los hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunta al usuario qué archivos revisar.
