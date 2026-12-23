// Configuración del agente de setteo. Lo que Iván puede querer cambiar está acá,
// sin tocar la lógica. Los secretos (claves) van en Cloudflare, nunca en este archivo.

export const ZONA_HORARIA = "America/Argentina/Buenos_Aires";

// Marca con la que se presenta el agente. "web" es la página de servicios (si está vacía, no la menciona).
export const MARCA = { nombre: "Glaink", web: "" };

// Horario en que el agente responde (hora de Buenos Aires). Lo que llega fuera de horario
// se contesta a la mañana, apenas abre, dentro de la ventana gratis de 24 h.
export const HORARIO = { desde: 9, hasta: 22 };

// Precios que el agente puede decir. Cambialos acá y volvé a publicar el agente.
export const PRECIOS = {
  base: {
    nombre: "Web publicada",
    precio: "ARS 290.000",
    incluye: "la web que ya vieron, ajustes de textos con ustedes, publicación en su dominio y 30 días de cambios",
  },
  mantenimiento: {
    nombre: "Mantenimiento mensual",
    precio: "ARS 29.000 por mes",
    incluye: "hosting, cambios de textos y horarios, seguridad e informe de visitas",
  },
  crecimiento: {
    nombre: "Web + crecimiento",
    precio: "ARS 490.000 + ARS 39.000 por mes",
    incluye: "todo lo anterior, más turnos online, 3 páginas por tratamiento o especialidad y perfil de Google ordenado",
    solo_rubros: ["odontologia", "abogados"],
  },
  pago: "50 % al aprobar la web, antes de publicarla, y 50 % cuando ya funciona en su dominio. Con Mercado Pago se puede en 3 cuotas.",
};

// Etapas del setteo, en orden. "llego" guarda la más alta alcanzada.
export const ETAPAS = [
  "sin_contactar", // está en la lista, Iván todavía no le escribió
  "contactado",    // Iván mandó el primer mensaje desde la app
  "respondio",     // contestó algo
  "interesado",    // vio la propuesta o hizo preguntas
  "oferta",        // el agente ya dio el precio
  "negociando",    // objeción de precio, tiempo o socio
  "listo",         // quiere avanzar: pasa a Iván para cobrar
  "pagado",        // lo marca Iván
  "publicada",     // lo marca Iván
];
export const ETAPAS_FINALES = ["perdido", "no_contactar", "frio"];

// Seguimiento
export const RECONTACTO_DIAS = [2, 5];       // días sin respuesta al primer mensaje → recontacto manual de Iván
export const EMPUJON_HORAS = 20;             // si no contesta al agente, un último mensaje antes de que cierre la ventana de 24 h
export const PAUSA_SI_ESCRIBE_IVAN_HORAS = 12; // si Iván escribe a mano a un lead, el agente se calla ese tiempo
export const HISTORIAL_MAX = 24;             // mensajes que ve el modelo por conversación

// Modelos: el rápido para casi todo, el fuerte cuando se habla de precio u objeciones.
export const MODELO_RAPIDO = "claude-haiku-5-5";
export const MODELO_CIERRE = "claude-sonnet-5-5";
export const ETAPAS_MODELO_CIERRE = ["oferta", "negociando"];

// Horarios de los avisos a Iván (hora de Buenos Aires)
export const HORA_LISTA_MANANA = 9;   // lista de recontactos del día
export const HORA_REPORTE_NOCHE = 20; // reporte del día
