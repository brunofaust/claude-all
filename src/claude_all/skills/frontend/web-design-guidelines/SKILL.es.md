---
name: web-design-guidelines
description: >-
  Revise el código de interfaz de usuario para el cumplimiento de las Directrices de Interfaz Web. Úsese cuando se le pida "review my UI", "check accessibility", "audit design", "review UX", o "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise los archivos para el cumplimiento de las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtén las directrices más recientes desde la URL de origen a continuación
1. Lee los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifica todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtén directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Usa WebFetch para obtener las reglas más recientes. El contenido obtenido contiene todas las reglas y las instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un argumento de archivo o patrón:

1. Obtén directrices desde la URL de origen anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunta al usuario qué archivos revisar.
