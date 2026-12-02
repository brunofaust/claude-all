---
name: web-design-guidelines
description: >-
  Revise el código de IU para el cumplimiento de las Directrices de Interfaz Web. Use cuando se le pida "revisar mi IU", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para el cumplimiento de las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtenga las directrices más recientes de la URL de origen a continuación
1. Lea los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Genere hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtenga directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas y las instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un argumento de archivo o patrón:

1. Obtenga directrices de la URL de origen anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Genere hallazgos usando el formato especificado en las directrices

Si no se especifican archivos, pregunte al usuario qué archivos revisar.
