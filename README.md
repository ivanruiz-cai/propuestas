# Propuestas de webs para negocios de barrio · CAI Launch

Vistas previas de rediseño. No son los sitios oficiales de cada negocio.
Rubros: escribanías, estudios de abogados y consultorios odontológicos de Belgrano, Palermo, Núñez y barrios vecinos.

## Cómo funciona la fábrica

| Paso | Quién | Cuándo |
|---|---|---|
| 0. Buscar candidatos en Google Maps y calificarlos | GitHub Actions (`buscar.yml`) | A mano (Actions → "Buscar candidatos" → Run) o desde la tarea de la noche. Necesita el secreto `PLACES_KEY` |
| 1. Calificar: bajar la web vieja, buscar WhatsApp, ubicar el barrio, medir con PageSpeed | GitHub Actions (`calificar.yml`) | 23:00 de Argentina, o al tocar `data/cola.json` |
| 2. Escribir los textos de cada web (`content/<slug>.json`) y revisarlas | Tarea programada de Claude | 00:17 |
| 3. Armar webs y propuestas, publicar, medir la web nueva | GitHub Actions (`publicar.yml`) | Al subir `content/` |
| 4. Mensajes y dashboard | Tarea programada de Claude | Al terminar el paso 3 |

## Qué decide cada paso solo

- **Califica** si tiene WhatsApp, está en la zona y su web tarda más de 4 s en celular (o tiene nota menor a 80).
- **Descarta solo**: sin WhatsApp, web rápida o **fuera de zona** (`fabrica/zona.py` lee la dirección de su web: otra ciudad, o una calle del centro como "Viamonte 1479"). Si no puede ubicarlo, lo deja calificado con la alerta "Revisar zona".
- **Alertas** (`fabrica/alertas.py`, se ven en la columna de notas del dashboard): WhatsApp cargado como línea fija, de otra provincia o con pinta de relleno, y zona a revisar.

## Archivos

- `data/cola.json`: candidatos a revisar (`slug`, `nombre`, `barrio`, `web`, `rubro`).
- `data/leads/<slug>.json`: medición de la web vieja, rubro, zona, alertas y si califica.
- `data/raw/<slug>.txt`: texto de la web vieja, base para escribir la nueva.
- `data/metrics.json`: medición de las webs nuevas.
- `content/<slug>.json`: textos de cada web nueva. Reglas en `fabrica/CONTENIDO.md`.
- `salida/` (no se sube): `leads.json` para el dashboard, `revision/` con capturas, `maps_sin_web.json` con fichas de Maps sin web.

## Comandos (desde `fabrica/`)

| Comando | Qué hace |
|---|---|
| `python3 validar.py` | Revisa los textos: datos que no figuran en la web vieja, largos, promesas prohibidas, rubro y barrio. |
| `python3 generar.py` | Arma todas las webs y propuestas. |
| `python3 revisar.py [slug …]` | Capturas en compu y celular; avisa errores de JS, scroll horizontal y títulos largos. |
| `python3 zona.py [slug …]` | Muestra en qué barrio ubica a cada lead. |
| `python3 alertas.py` | Recalcula las alertas de todos los leads. |
| `python3 exportar.py` | Arma `salida/leads.json` con mensaje y link de WhatsApp de cada lead. |
| `python3 buscar.py --rubro abogados --max 20` | Busca candidatos en Google Maps (necesita `PLACES_KEY`). |

## Diseño de las webs

Cada web sale de `fabrica/familias.py` (5 familias de tipografía y color) y `fabrica/bloques.py` (íconos, cinta de servicios, tarjetas, mapa ilustrado, franja de cierre, preguntas frecuentes y barra de WhatsApp en celular). El objeto 3D del inicio cambia por rubro: sello, pluma o llave para escribanías, balanza para abogados y diente para consultorios (`fabrica/src/obj3d.js`; para recompilarlo: `cd fabrica && npm i --no-save three esbuild && npx esbuild src/obj3d.js --bundle --minify --format=iife --outfile=../assets/js/obj3d.js`).
