const $ = s => document.querySelector(s);
const esc = t => String(t ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const plano = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;

const recordar = clave => { try { return JSON.parse(localStorage.getItem(clave)); } catch { return null; } };
const anotar = (clave, valor) => { try { localStorage.setItem(clave, JSON.stringify(valor)); } catch { /* en privado no se puede guardar */ } };

const TIPOS = {
  museo: ['Museos', 'Museo', '<path d="M4 9.5 12 4l8 5.5M5 20h14M7 10v7M12 10v7M17 10v7"/>'],
  galeria: ['Galerías', 'Galería', '<path d="M4 6h16v13H4zM7.5 15.5l3-4 2.5 3 1.8-2 2.2 3"/>'],
  teatro: ['Teatros', 'Teatro', '<path d="M5 5c4 1.5 10 1.5 14 0v7c0 4-3 7-7 7s-7-3-7-7zM9 10h.1M15 10h.1M9 14c1.8 1.6 4.2 1.6 6 0"/>'],
  centro: ['Centros culturales', 'Centro cultural', '<path d="M4 20V10l8-5 8 5v10M4 20h16M10 20v-5h4v5"/>'],
  biblioteca: ['Bibliotecas', 'Biblioteca', '<path d="M12 7c-2-1.6-5-2-8-2v13c3 0 6 .4 8 2 2-1.6 5-2 8-2V5c-3 0-6 .4-8 2zM12 7v13"/>'],
  cine: ['Cines', 'Cine', '<path d="M4 6h16v12H4zM8 6v12M16 6v12M4 10h4M4 14h4M16 10h4M16 14h4"/>'],
  anfiteatro: ['Anfiteatros', 'Anfiteatro', '<path d="M3 9c5 9 13 9 18 0M6.5 8c3 5.5 8 5.5 11 0M10 7.5c1 1.5 3 1.5 4 0"/>'],
  planetario: ['Planetarios', 'Planetario', '<circle cx="12" cy="12" r="5"/><path d="M6.5 14.5C3.5 17 3 18.5 4 19.3c1.7 1.3 7-1.8 11-6s6-8 4.7-9c-.9-.8-3 .2-5.5 2"/>'],
};
const trazo = d => `<svg class="g" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const icono = t => trazo(TIPOS[t][2]);
const PIN = trazo('<path d="M12 21c4.6-5 7-8.3 7-11.4A7 7 0 0 0 5 9.6C5 12.7 7.4 16 12 21z"/><circle cx="12" cy="9.6" r="2.4"/>');
const RELOJ = trazo('<circle cx="12" cy="12" r="8.2"/><path d="M12 7.5V12l3 2"/>');
const ENTRADA = trazo('<path d="M4 8.5V6h16v2.5a3.5 3.5 0 0 0 0 7V18H4v-2.5a3.5 3.5 0 0 0 0-7zM14 6v2.5M14 11v2M14 15.5V18"/>');
const HUELLA = trazo('<path d="M12 12c2.6 0 5 3 5 5.3 0 1.6-1.2 2.4-2.6 2.2-.9-.1-1.5-.4-2.4-.4s-1.5.3-2.4.4C8.2 19.7 7 18.9 7 17.3 7 15 9.4 12 12 12z"/><ellipse cx="6" cy="11" rx="1.5" ry="2"/><ellipse cx="9.5" cy="6.8" rx="1.5" ry="2.1"/><ellipse cx="14.5" cy="6.8" rx="1.5" ry="2.1"/><ellipse cx="18" cy="11" rx="1.5" ry="2"/>');
const RUEDAS = trazo('<circle cx="10.5" cy="4.3" r="1.5"/><path d="M10.5 7.5v6h5l2.5 5.5 1.5-.7M10.5 10h4"/><path d="M8 11.5a5 5 0 1 0 6.5 6.5"/>');
const AVISO = trazo('<circle cx="12" cy="12" r="8.2"/><path d="M12 8v4.6M12 15.7v.1"/>');
const CASA = trazo('<path d="M4 11.5 12 5l8 6.5M6.5 10v9h11v-9"/>');
const AGENDAR = trazo('<path d="M5 7h14v12H5zM5 11h14M9 4.5v4M15 4.5v4M12 12.8v4.4M9.8 15h4.4"/>');
const AGENDA = trazo('<path d="M5 7h14v12H5zM5 11h14M9 4.5v4M15 4.5v4"/>');
const REDES = { instagram: 'Instagram', facebook: 'Facebook', x: 'X', youtube: 'YouTube', tiktok: 'TikTok' };
const MARCADOR = trazo('<path d="M7 4.5h10v15.5l-5-4.2-5 4.2z"/>');
const NOTA = trazo('<path d="M9.5 17.5V5.5l9-1.5v12"/><circle cx="7" cy="17.5" r="2.5"/><circle cx="16" cy="16" r="2.5"/>');
const AFUERA = trazo('<path d="M9 6h9v9M18 6 6.5 17.5"/>');

let lineas, estaciones, lugares, historial, red = null;
let vista = { seccion: 'mapa' }, minutos = 15, tipo = null, todos = false;
const sabemos = l => l.resumen || l.horario || l.redes || l.actividades || l.gratis !== undefined || l.accesible !== undefined;

function preparar(datos) {
  lineas = Object.fromEntries(datos.lineas.map(l => [l.id, l]));
  estaciones = Object.fromEntries(datos.estaciones.map(e => [e.id, e]));
  lugares = Object.fromEntries(datos.lugares.map(l => [l.id, l]));
  historial = datos.historial;
  for (const l of datos.lugares) l.cercanas = [];
  for (const e of datos.estaciones) for (const [lugar, metros, min] of e.cerca) lugares[lugar].cercanas.push({ lugar, estacion: e.id, metros, min });
  for (const l of datos.lugares) l.cerca = masCercana(l.id);
}

const paradas = (l, ids) => ids ? l.cercanas.filter(c => ids.includes(c.estacion)) : l.cercanas;
const masCercana = (lugar, ids) => paradas(lugares[lugar], ids).reduce((mejor, c) => !mejor || c.metros < mejor.metros ? c : mejor, null);

function lugaresDeLinea(id) {
  const orden = lineas[id].estaciones;
  const ids = new Set(orden.flatMap(e => estaciones[e].cerca.map(c => c[0])));
  return [...ids].map(l => masCercana(l, orden)).sort((a, b) => orden.indexOf(a.estacion) - orden.indexOf(b.estacion) || a.metros - b.metros);
}

const claro = c => {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b > .22;
};
const sobre = c => claro(c) ? '#16191d' : '#ffffff';
const tinte = l => `--c:${lineas[l].color};--t:${sobre(lineas[l].color)}`;
const insignia = l => `<span class="insignia" style="${tinte(l)}">${l}</span>`;

const cierre = (id, l) => red?.cerradas.find(c => c.estacion === id && (!l || c.linea === l));
const cerrada = id => estaciones[id].lineas.every(l => cierre(id, l));
const fecha = (s, opciones) => new Date(s * 1000).toLocaleString('es-CL', { timeZone: 'America/Santiago', hour12: false, ...opciones });
const hora = s => fecha(s, { hour: '2-digit', minute: '2-digit' });
const dia = s => fecha(s, { day: 'numeric', month: 'short' });
const ahora = () => hora(Date.now() / 1000);
const CIERRA = 23 * 60, ABRE = { 6: '06:30', 7: '07:30' };  // horario que publica el Metro; de lunes a viernes abre a las 06:00
const enMinutos = h => { const [a, b] = h.split(':').map(Number); return a % 24 * 60 + b; };
const comoHora = n => `${String(Math.floor(n / 60) % 24).padStart(2, '0')}:${String(n % 60).padStart(2, '0')}`;
function deNoche(s) {
  const f = diaDe(new Date(s * 1000)), t = enMinutos(hora(s));
  return t >= CIERRA || t < enMinutos(IRRENUNCIABLES.includes(f.slice(5)) ? ABRE[7] : ABRE[semana(f)] ?? '06:00');
}

const esWeb = url => /^https?:\/\/[\w.-]+\.\w{2,}(\/|$|\?|#)/i.test(url ?? '');  // los datos vienen de otros sitios: un enlace con código no pasa
const enlace = (url, texto) => esWeb(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener">${texto}${AFUERA}</a>` : '';
function comoLlegar(l, e) {
  const desde = e ? `&origin=${e.lat},${e.lon}&travelmode=walking` : '&travelmode=transit';
  const url = `https://www.google.com/maps/dir/?api=1${desde}&destination=${l.lat},${l.lon}`;
  return `<a class="llegar" href="${esc(url)}" target="_blank" rel="noopener" aria-label="Cómo llegar a ${esc(l.nombre)}, se abre en Google Maps">${PIN}Cómo llegar${AFUERA}</a>`;
}
const diaDe = d => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Santiago' }).format(d);
const hoy = () => diaDe(new Date());
const quieto = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
