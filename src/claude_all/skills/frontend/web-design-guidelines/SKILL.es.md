---
name: web-design-guidelines
description: >-
  Revise código UI para cumplimiento con Web Interface Guidelines. Usar cuando pidan "revisar mi UI", "verificar accesibilidad", "auditar diseño", "revisar UX", o "verificar mi sitio contra mejores prácticas".
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines

Revise archivos para cumplimiento con Web Interface Guidelines.

## Cómo Funciona

1. Obtenga las directrices más recientes de la URL fuente abajo
1. Lea los archivos especificados (o pregunte al usuario por archivos/patrón)
1. Verifique contra todas las reglas en las directrices obtenidas
1. Salida de hallazgos en formato terso `archivo:línea`

## Fuente de las Directrices

Obtenga directrices frescas antes de cada revisión:

```
https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
```

Use WebFetch para recuperar las reglas más recientes. El contenido obtenido contiene todas las reglas e instrucciones de formato de salida.

## Uso

Cuando un usuario proporciona un argumento de archivo o patrón:

1. Obtenga directrices de la URL fuente arriba
1. Lea los archivos especificados
1. Aplique todas las reglas de las directrices obtenidas
1. Salida de hallazgos usando el formato especificado en las directrices

Si no se especifican archivos, pregunte al usuario qué archivos revisar.
