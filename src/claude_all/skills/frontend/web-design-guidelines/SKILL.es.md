---
name: web-design-guidelines
description: >-
  Revise el código de la interfaz en cuanto al cumplimiento de las Web Interface Guidelines. Úselo cuando se le pida "revisar mi UI", "verificar la accesibilidad", "auditar el diseño", "revisar la UX" o "verificar mi sitio según las prácticas recomendadas".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise archivos en cuanto al cumplimiento de las Web Interface Guidelines.

## Cómo funciona

1. Obtenga las directrices más recientes en la URL de origen siguiente
1. Lea los archivos especificados (o solicite al usuario los archivos o el patrón)
1. Verifique el cumplimiento de todas las reglas de las directrices obtenidas
1. Emita los hallazgos en el formato conciso `file:line`

## Fuente de las directrices

Obtenga directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas y las instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un archivo o un patrón como argumento:

1. Obtenga las directrices desde la URL de origen anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Emita los hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunte al usuario qué archivos revisar.
