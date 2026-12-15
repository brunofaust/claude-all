---
name: web-design-guidelines
description: >-
  Revisa el código de interfaz de usuario para verificar su conformidad con las Web Interface Guidelines. Úsalo cuando te pidan "review my UI", "check accessibility", "audit design", "review UX" o "check my site against best practices".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revisa los archivos para verificar su conformidad con las Web Interface Guidelines.

## Cómo funciona

1. Obtén las pautas más recientes desde la URL de origen siguiente
1. Lee los archivos especificados (o pide al usuario los archivos o el patrón)
1. Verifica contra todas las reglas de las pautas obtenidas
1. Muestra los hallazgos en el formato conciso `file:line`

## Fuente de las pautas

Obtén pautas actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Usa WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas y las instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un archivo o un patrón como argumento:

1. Obtén las pautas desde la URL de origen anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las pautas obtenidas
1. Muestra los hallazgos usando el formato especificado en las pautas

Si no se especifica ningún archivo, pregunta al usuario qué archivos revisar.
