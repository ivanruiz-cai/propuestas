-- Base de datos del agente (Cloudflare D1). Se crea una vez con:
-- npx wrangler d1 execute cai-setter --remote --file=schema.sql

CREATE TABLE IF NOT EXISTS leads (
  clave TEXT PRIMARY KEY,          -- últimos 10 dígitos del WhatsApp
  phone TEXT NOT NULL,             -- número completo, como se le escribe
  slug TEXT UNIQUE,
  nombre TEXT, rubro TEXT, barrio TEXT,
  propuesta TEXT, web_nueva TEXT,
  cel_antes_s REAL, cel_antes_nota INTEGER, cel_despues_s REAL,
  sin_web INTEGER DEFAULT 0,
  puntaje INTEGER,
  mensaje1 TEXT,
  linea TEXT,                      -- phone_number_id de la línea que habla con este lead
  etapa TEXT DEFAULT 'sin_contactar',
  llego TEXT DEFAULT 'sin_contactar',
  notas TEXT, resumen TEXT,
  contactado_at INTEGER, ultimo_in INTEGER, ultimo_out INTEGER, empujon_at INTEGER,
  humano_hasta INTEGER, volver_a TEXT, vista_bajada INTEGER DEFAULT 0,
  atendido_in INTEGER,             -- último mensaje entrante que el agente ya procesó
  actualizado INTEGER
);

CREATE TABLE IF NOT EXISTS mensajes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  clave TEXT NOT NULL,
  dir TEXT NOT NULL,               -- in | agente | ivan | sistema
  texto TEXT,
  ts INTEGER NOT NULL,
  wamid TEXT UNIQUE
);
CREATE INDEX IF NOT EXISTS mensajes_clave_ts ON mensajes (clave, ts);

CREATE TABLE IF NOT EXISTS eventos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  clave TEXT, tipo TEXT NOT NULL, detalle TEXT, ts INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS eventos_ts ON eventos (ts);

CREATE TABLE IF NOT EXISTS estado (
  k TEXT PRIMARY KEY,
  v TEXT
);

CREATE TABLE IF NOT EXISTS uso (
  fecha TEXT PRIMARY KEY,
  llamadas INTEGER DEFAULT 0,
  tokens_in INTEGER DEFAULT 0,
  tokens_out INTEGER DEFAULT 0,
  cache_leidos INTEGER DEFAULT 0,
  usd REAL DEFAULT 0
);
