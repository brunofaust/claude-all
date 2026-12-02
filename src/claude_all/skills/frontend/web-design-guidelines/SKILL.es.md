---
name: web-design-guidelines
description: >-
  Revise código de UI para conformidad con las Directrices de Interfaz Web. Úsela cuando se le pida "revisar mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para conformidad con las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtenga las directrices más recientes desde la URL de origen a continuación
1. Lea los archivos especificados (o pida al usuario archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtenga directrices frescas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las últimas reglas. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando un usuario proporcione un archivo o un argumento de patrón:

1. Obtenga directrices de la fuente URL anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifican archivos, pregunte al usuario qué archivos revisar.
