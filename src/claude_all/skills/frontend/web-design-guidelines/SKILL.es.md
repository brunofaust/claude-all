---
name: web-design-guidelines
description: >-
  Revise el código de UI para el cumplimiento de las Directrices de Interfaz Web. Úsese cuando se le solicite "revisar mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX" o "verificar mi sitio contra las mejores prácticas".
argument-hint: <file-or-pattern>
---

# Directrices de Interfaz Web

Revise archivos para el cumplimiento de las Directrices de Interfaz Web.

## Cómo Funciona

1. Obtén las directrices más recientes desde la URL a continuación
1. Lee los archivos especificados (o solicite al usuario archivos/patrón)
1. Verifica contra todas las reglas en las directrices obtenidas
1. Emite los hallazgos en el formato conciso `file:line`

## Fuente de las Directrices

Obtén directrices actualizadas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Usa WebFetch para recuperar las últimas reglas. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando el usuario proporcione un argumento de archivo o patrón:

1. Obtiene directrices de la URL anterior
1. Lee los archivos especificados
1. Aplica todas las reglas de las directrices obtenidas
1. Muestra hallazgos usando el formato especificado en las directrices

Si no se especifican archivos, pregúntele al usuario qué archivos revisar.
