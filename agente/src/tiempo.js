import { ZONA_HORARIA } from "./config.js";

// Fecha y hora de Buenos Aires, sin librerías.
export function partes(ms = Date.now()) {
  const f = new Intl.DateTimeFormat("en-CA", {
    timeZone: ZONA_HORARIA, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false,
  }).formatToParts(new Date(ms));
  const g = (t) => f.find((p) => p.type === t)?.value;
  return { fecha: `${g("year")}-${g("month")}-${g("day")}`, hora: Number(g("hour")) % 24, minuto: Number(g("minute")) };
}
export const hoy = (ms) => partes(ms).fecha;
export const dias = (desde, hasta = Date.now()) => Math.floor((hasta - desde) / 864e5);
export const HORA = 36e5;

export function cuando(ms) {
  if (!ms) return "-";
  const p = partes(ms);
  const h = `${String(p.hora).padStart(2, "0")}:${String(p.minuto).padStart(2, "0")}`;
  return p.fecha === hoy() ? `hoy ${h}` : `${p.fecha.slice(8)}/${p.fecha.slice(5, 7)} ${h}`;
}
