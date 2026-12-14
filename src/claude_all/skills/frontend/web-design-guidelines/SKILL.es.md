---
name: web-design-guidelines
description: >-
  Revise el código de IU para cumplimiento con las Directrices de Interfaz Web. Use cuando se le solicite "revisar mi IU", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para cumplimiento con las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtenga las directrices más recientes de la URL de origen a continuación
1. Lea los archivos especificados (o solicite archivos/patrón al usuario)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtenga directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando el usuario proporcione un archivo o patrón:

1. Obtenga directrices de la fuente anterior
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunte al usuario qué archivos revisar.
