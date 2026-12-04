# Cómo escribir `content/<slug>.json`

Un archivo por lead calificado (`data/leads/<slug>.json` con `"estado": "califica"`, sin `"a_medida": true`, y sin `content/<slug>.json` todavía).
La fuente es **solo** `data/raw/<slug>.txt` (el texto de su web actual) y `data/leads/<slug>.json`. Modelo completo: `fabrica/ejemplo.json`.

## Reglas que no se rompen
1. **Nada inventado.** Número de registro, dirección, piso, horario, correo, teléfonos, nombres de escribanos, años de trayectoria y especialidades tienen que figurar en el texto de su web. Si no está, el campo va vacío (`""`, `[]`) o se omite. `validar.py` lo revisa.
2. `wa` es el `whatsapp` de `data/leads/<slug>.json`, sin cambios.
3. Español rioplatense con voseo, claro, sin superlativos ni promesas ("la mejor", "garantizado", "líderes").
4. Nombres de trámites como los diría un cliente: "Poder para vender", no "Otorgamiento de mandato".

## Campos
| Campo | Qué va |
|---|---|
| `rubro` | `escribania` (o vacío), `abogados` u `odontologia`, igual que en `data/leads/<slug>.json`. Cambia los textos fijos (menú, botones, contacto) y el objeto 3D del inicio. |
| `slug`, `name`, `brand` | `name` como figura en su web. `brand`: versión corta para el menú (máx. 28 caracteres). |
| `registro` | Solo dígitos, si su web lo dice. Si no, `""`. |
| `barrio` | Del lead. |
| `desc` | Meta descripción, 120–160 caracteres, con barrio y 3 trámites. |
| `h1` | Dos líneas, cada una de máx. 20 caracteres (si no, se parten en tres o cuatro renglones). Habla del beneficio para el cliente y suena a esta escribanía (su barrio, su especialidad, cómo atienden). Que no se repita entre leads. |
| `lead` | Una oración de máx. 170 caracteres: qué hacen, dónde, cómo atienden. |
| `street`, `addr_lines` | Dirección real; `addr_lines` en 1–2 líneas. |
| `email`, `phones`, `hours`, `instagram`, `instagram_show` | Solo si están. `phones`: formato `4771-0904`. `hours`: `[["Lunes a viernes","10 a 17 h"]]`. |
| `facts` | Exactamente 4 pares `[etiqueta, valor]` con datos reales: registro, dirección, horario, WhatsApp. Si falta alguno, usá barrio, escribano a cargo o "Atención: con turno". |
| `groups` | 3 o 4 grupos `[nombre, [trámites]]`, 2–6 trámites cada uno, tomados de su web. |
| `chips` | 4–6 palabras sueltas para el buscador ("Poder", "Viaje"). |
| `tram_h2`, `tram_lead` | Título y bajada de la sección de trámites. |
| `process` | `kicker`, `h2`, `nav` (texto del menú, máx. 18 caracteres) y 4 `steps` `{h, p, note}` que cuentan su trámite principal antes de firmar. `note`: máx. 4 palabras. Opcional `paper`: 5 rótulos en mayúsculas de las partes del documento de ese trámite. |
| `ext` | Solo si su web menciona apostillas, exterior o legalizaciones: `{kicker, h2, lead, stops:[3 × {h,p}]}`. Si no, `null`. |
| `contact_h2` | Opcional. Por defecto "Vení a la escribanía". |
| `faq` | Opcional. Solo si su web tiene preguntas frecuentes: `[["pregunta", "respuesta"], …]`, hasta 8, con sus respuestas resumidas (sin agregar datos). Suma la sección "Preguntas" al menú. |
| `cierre_h2`, `cierre_p` | Opcionales. Título y bajada de la franja de cierre antes del contacto. Por defecto, uno por rubro ("¿Querés pedir un turno?"). |
| `theme` | Vacío: se reparte solo entre `tinta`, `bosque`, `lacre`, `cobalto`, `ciruela` y queda fijado al armar la web. Elegí uno solo si encaja claramente con su marca. |
| `lote` | Fecha de hoy, `AAAA-MM-DD`. |

Antes de subir:
1. `cd fabrica && python3 validar.py` tiene que terminar sin errores. Los "(aviso)" no frenan, pero conviene mirarlos (h1 repetido, celular en `phones`, sin dirección).
2. `python3 generar.py` y después `python3 revisar.py` (sin argumentos revisa el lote más reciente): abre cada web en compu y celular y avisa si hay errores de JavaScript, scroll horizontal o un h1 de más de 4 renglones. Las capturas quedan en `salida/revision/index.html`.

## Otros rubros
- **Abogados** (`"rubro": "abogados"`): `registro` vacío (la matrícula, si figura, va en `facts`). `groups` son áreas de práctica con los casos como los diría un cliente ("Me despidieron", "Divorcio de común acuerdo"). Nada de promesas de resultado ("ganamos", "cobrás seguro"). `process` cuenta la primera consulta y lo que sigue; `paper` opcional (por defecto CONSULTANTE, HECHOS, DOCUMENTACIÓN, ESTRATEGIA, PRESENTACIÓN). `ext`: `null`.
- **Odontología** (`"rubro": "odontologia"`): `registro` vacío (la matrícula, si figura, va en `facts`). `groups` son tratamientos tal como figuran en su web; obras sociales solo si las nombran. Nada de promesas de salud ("sin dolor", "resultados garantizados"). `process` cuenta la primera consulta y el plan de tratamiento; `paper` opcional (por defecto PACIENTE, DIAGNÓSTICO, TRATAMIENTO, CONTROLES, ALTA). `ext`: `null`.
- `contact_h2` por defecto: "Vení al estudio" / "Vení al consultorio". `kicker_hero` conviene usarlo ("Odontología en Belgrano", "Abogados laboralistas · Palermo").
