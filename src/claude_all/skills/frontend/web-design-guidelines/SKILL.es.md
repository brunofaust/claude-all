---
name: web-design-guidelines
description: >-
  Revise el código de UI para el cumplimiento de las Directrices de Interfaz Web. Use cuando se le pida "revisar mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para el cumplimiento de las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtenga las directrices más recientes de la URL de origen a continuación
1. Lea los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de Directrices

Obtenga directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las últimas reglas. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando un usuario proporcione un argumento de archivo o patrón:

1. Obtenga directrices de la URL de origen anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunte al usuario qué archivos revisar.
