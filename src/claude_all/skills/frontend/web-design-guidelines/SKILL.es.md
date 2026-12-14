---
name: web-design-guidelines
description: >-
  Revise el código de interfaz de usuario para el cumplimiento de las Directrices de Interfaz Web. Use cuando se le solicite "revisa mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para el cumplimiento de las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtenga las directrices más recientes desde la URL a continuación
1. Lea los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `archivo:línea`

## Fuente de las Directrices

Obtenga directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para obtener las reglas más recientes. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando el usuario proporcione un archivo o argumento de patrón:

1. Obtenga las directrices desde la URL anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunte al usuario qué archivos revisar.
