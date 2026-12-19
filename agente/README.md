# Agente de setteo (WhatsApp 24/7)

Responde a los leads que contestan el primer mensaje, los lleva hasta "quiero avanzar" y te pasa la conversación para cobrar. Corre en Cloudflare Workers (plan gratis) y usa Claude por API.

## Cómo funciona

1. Vos mandás el primer mensaje y los recontactos desde la app de WhatsApp Business (gratis). Con la coexistencia, esos mensajes le llegan al agente como "eco" y marcan al lead como contactado.
2. Cuando el lead responde, se abre la ventana de 24 h de WhatsApp: el agente contesta en segundos y todo lo que manda dentro de esa ventana es gratis (1.000 mensajes por número por mes).
3. Si escribís vos a mano en una conversación, el agente se calla 12 horas.
4. Cuando el lead quiere avanzar, pide hablar con una persona o hay un problema, te avisa por WhatsApp.
5. A las 9 te manda la lista de recontactos del día (con links listos) y a las 20 el reporte.
6. Panel en vivo: `https://<tu-worker>.workers.dev/panel`.

## Comandos (escribile a la línea A desde tu número personal)

`estado` · `hoy` · `lead <slug>` · `tomo <slug>` · `suelto <slug>` · `pagado <slug>` · `publicada <slug>` · `perdido <slug>` · `nota <slug>: texto` · `pausa` · `seguir`

## Archivos

- `src/prompt.js`: el guion de setteo (etapas, respuestas a objeciones, reglas por rubro).
- `src/config.js`: precios, días de recontacto, horarios y modelos. Lo que más vas a querer cambiar.
- `src/agente.js`: qué hacer con cada mensaje. `src/reportes.js`: recontactos, empujones y reportes. `src/panel.js`: el panel.
- `test/simular.mjs`: simulador completo sin WhatsApp ni Claude reales. `npm run probar`.

## Puesta en marcha

1. Cloudflare: cuenta gratis. Crear la base: `npx wrangler d1 create cai-setter`, copiar el id en `wrangler.toml` y correr `npx wrangler d1 execute cai-setter --remote --file=schema.sql`.
2. Cargar los secretos con `npx wrangler secret put NOMBRE`: `ANTHROPIC_API_KEY`, `WA_CLAVE_A`, `WA_CLAVE_B`, `IVAN_PHONE`, `WEBHOOK_CLAVE`, `VERIFY_TOKEN`, `AGENTE_TOKEN`, `PANEL_CLAVE`.
3. Completar en `wrangler.toml` los `phone_number_id` de las dos líneas y la URL del panel. Publicar con `npx wrangler deploy` (o con el workflow "Agente de setteo", cargando `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID` en los secretos de GitHub).
4. En el proveedor de WhatsApp, apuntar el webhook a `https://<tu-worker>.workers.dev/webhook/<WEBHOOK_CLAVE>` con el token `VERIFY_TOKEN`, y activar los eventos `messages` y `smb_message_echoes`.
5. Crear y hacer aprobar la plantilla `aviso_agente` (categoría utilidad, español de Argentina): "Hola Iván, el agente tiene novedades: {{1}}. Respondé cualquier cosa para ver el detalle."
6. Cargar `AGENTE_URL` y `AGENTE_TOKEN` en los secretos de GitHub: los leads se cargan solos cada mañana y cada vez que se publican webs nuevas.
7. Probar escribiéndole a la línea desde un número cargado como lead de prueba, y mirar el panel.
