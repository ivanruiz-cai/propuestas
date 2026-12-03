# Propuestas de webs para escribanías · CAI Launch

Vistas previas de rediseño. No son los sitios oficiales de cada escribanía.

## Cómo funciona la fábrica

| Paso | Quién | Cuándo |
|---|---|---|
| 1. Calificar: bajar la web vieja, buscar WhatsApp, medir con PageSpeed | GitHub Actions (`calificar.yml`) | 23:00 de Argentina, o al tocar `data/cola.json` |
| 2. Escribir los textos de cada web (`content/<slug>.json`) | Tarea programada de Claude | 00:30 |
| 3. Armar webs y propuestas, publicar, medir la web nueva | GitHub Actions (`publicar.yml`) | Al subir `content/` |
| 4. Mensajes y dashboard | Tarea programada de Claude | Al terminar el paso 3 |

- `data/cola.json`: candidatos a revisar.
- `data/leads/<slug>.json`: medición de la web vieja y si califica.
- `data/raw/<slug>.txt`: texto de la web vieja, base para escribir la nueva.
- `data/metrics.json`: medición de las webs nuevas.
- `fabrica/CONTENIDO.md`: reglas para escribir cada web.
