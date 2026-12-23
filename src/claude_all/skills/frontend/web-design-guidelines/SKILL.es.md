---
name: web-design-guidelines
description: >-
  Revise el código de UI para cumplir con las Directrices de Interfaz Web. Usa cuando se te pida "revisar mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para cumplir con las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtén las directrices más recientes desde la URL a continuación
1. Lee los archivos especificados (o solicita al usuario archivos/patrón)
1. Verifica contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtén directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Usa WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando un usuario proporcione un archivo o argumento de patrón:

1. Obtén directrices de la fuente anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifica ningún archivo, pregunta al usuario qué archivos revisar.
