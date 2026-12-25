import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const web = new URL('../web/js/', import.meta.url);
const ARCHIVOS = ['comun', 'viaje', 'quiero', 'ficha', 'hoy', 'colabora'];

// Un día fijo y una página vacía: aquí se prueba lo que decide la página, no cómo se ve.
function abrir(ahora) {
  const nada = new Proxy(function () {}, { get: (_, k) => k === Symbol.toPrimitive ? () => '' : nada, set: () => true, apply: () => nada });
  class Reloj extends Date {
    constructor(...x) { super(...(x.length ? x : [ahora])); }
    static now() { return new Date(ahora).getTime(); }
  }
  const c = vm.createContext({ document: { querySelector: () => nada, querySelectorAll: () => [], documentElement: nada }, window: {}, localStorage: { getItem: () => null, setItem() {} },
    Date: Reloj, Intl, URL, URLSearchParams, matchMedia: () => ({ matches: true }), METROS_MIN: 80 / 1.3, marcas: {}, panel: nada, console,
    distancia: (a, b) => 1000 * Math.hypot(a.lat - b.lat, a.lon - b.lon) });
  vm.runInContext(ARCHIVOS.map(a => readFileSync(new URL(`${a}.js`, web), 'utf8')).join('\n'), c);
  return codigo => vm.runInContext(codigo, c);
}
const igual = (a, b) => assert.deepEqual(JSON.parse(JSON.stringify(a)), b);

const RED = `preparar({
  lineas: [{ id: 'L1', nombre: 'Línea 1', color: '#cc0000', trazo: [], estaciones: ['a', 'b', 'c'] }, { id: 'L2', nombre: 'Línea 2', color: '#ffbe2e', trazo: [], estaciones: ['d', 'b', 'e'] }],
  estaciones: [['a', ['L1'], []], ['b', ['L1', 'L2'], [['m', 200, 3]]], ['c', ['L1'], []], ['d', ['L2'], []], ['e', ['L2'], [['t', 100, 2]]]].map(([id, lineas, cerca]) => ({ id, nombre: id.toUpperCase(), lat: -33.4, lon: -70.6, lineas, cerca })),
  lugares: [
    { id: 'm', nombre: 'Museo', tipo: 'museo', lat: -33.4, lon: -70.6, gratis: 1, resumen: 'x', abre: { 2: [['10:00', '18:00']], 3: [['10:00', '18:00']] }, fechas: { '2027-01-06': [], '2027-01-05': [['10:00', '14:00']] } },
    { id: 't', nombre: 'Teatro', tipo: 'teatro', lat: -33.41, lon: -70.61, gratis: 0 },
  ], comunas: [], historial: { meses: [], lugares: [] },
})`;
const enero = hora => { const e = abrir(`2027-01-12T${hora}:00-03:00`); e(RED); return e; };  // es martes

test('un lugar está cerrado, abierto o no se sabe', () => {
  const e = enero('12:00');
  igual(e(`turnosDel(lugares.m, '2027-01-12')`), [['10:00', '18:00']]);
  igual(e(`turnosDel(lugares.m, '2027-01-11')`), []);
  igual(e(`turnosDel(lugares.m, '2027-01-05')`), [['10:00', '14:00']]);
  igual(e(`turnosDel(lugares.m, '2027-01-06')`), []);
  igual(e(`turnosDel(lugares.m, '2027-05-01')`), []);
  assert.equal(e(`turnosDel(lugares.t, '2027-01-12')`), null);
});

test('hoy solo sirve lo que todavía se alcanza a ver', () => {
  const e = enero('17:30');
  assert.equal(e(`alcanza(['17:00'], '2027-01-12')`), false);
  assert.equal(e(`alcanza(['18:00'], '2027-01-12')`), true);
  assert.equal(e(`alcanza(['18:00'], '2027-01-12', 40)`), false);
  assert.equal(e(`alcanza(['10:00', '18:00'], '2027-01-12')`), false);
  assert.equal(e(`alcanza(['10:00', '18:15'], '2027-01-12')`), true);
  assert.equal(e(`alcanza(['10:00'], '2027-01-13')`), true);
});

test('las horas de una actividad', () => {
  const e = enero('12:00'), obra = `{ clase: 'teatro', titulo: 'Obra', desde: '2027-01-12', hasta: '2027-01-30', dias: '26', hora: '11:00 y 20:00' }`;
  igual(e(`horasDe(lugares.t, ${obra}, '2027-01-12')`), [['20:00']]);
  igual(e(`horasDe(lugares.t, ${obra}, '2027-01-16')`), [['11:00'], ['20:00']]);
  igual(e(`horasDe(lugares.t, ${obra}, '2027-01-13')`), []);
  const muestra = `{ clase: 'exposicion', titulo: 'Muestra', desde: '2027-01-01', hasta: '2027-02-01', hora: '12:00 a 20:00' }`;
  igual(e(`horasDe(lugares.m, ${muestra}, '2027-01-19')`), [['12:00', '18:00']]);
  igual(e(`horasDe(lugares.m, ${muestra}, '2027-01-18')`), []);
  igual(e(`horasDe(lugares.t, { ...${muestra}, hora: undefined }, '2027-01-19')`), []);
});

test('cada idea va en su grupo', () => {
  const e = enero('09:00');
  e(`lugares.m.actividades = [
    { clase: 'visita', titulo: 'Charla', desde: '2027-01-12', hasta: '2027-01-12', hora: '15:00' },
    { clase: 'exposicion', titulo: 'Por cerrar', desde: '2026-08-01', hasta: '2027-01-15' },
    { clase: 'exposicion', titulo: 'Nueva', desde: '2027-01-10', hasta: '2027-06-01' },
    { clase: 'pelicula', titulo: 'Película', desde: '2027-01-12', hasta: '2027-01-12', hora: '16:00', precio: 'desde $3.000' }]`);
  const g = JSON.parse(e(`JSON.stringify(Object.fromEntries(Object.entries(sugerir('2027-01-12', '', false)).map(([g, l]) => [g, l.map(x => x.a?.titulo ?? x.l.nombre)])))`));
  assert.deepEqual(g, { recientes: ['Nueva'], cine: ['Película'], escena: [], ultimas: ['Por cerrar'], ninos: [], otras: ['Charla'], gratis: [] });
  assert.equal(e(`sugerir('2027-01-12', '', true).cine.length`), 0);
});

test('el viaje cuenta transbordos y no cambia de línea donde está cerrado', () => {
  const e = enero('12:00');
  igual(e(`(({ n, cambios, lineas }) => ({ n, cambios, lineas }))(viajes('a').e)`), { n: 2, cambios: ['b'], lineas: ['L1', 'L2'] });
  e(`red = { cerradas: [{ estacion: 'b', linea: 'L1' }] }`);
  assert.equal(e(`viajes('a').e`), undefined);
});

test('avisa si la función termina sin Metro para volver', () => {
  const e = enero('12:00');
  assert.match(e(`vuelta('21:00', { dura: 150 }, { min: 5 })`), /ya sin Metro/);
  assert.match(e(`vuelta('21:00', { dura: 100 }, { min: 5 })`), /justo/);
  assert.equal(e(`vuelta('19:00', { dura: 60 }, { min: 5 })`), false);
});

test('un enlace con código no llega a la página', () => {
  const e = enero('12:00');
  for (const malo of ['javascript:alert(1)', ' javascript:alert(1)', 'data:text/html,x', 'https://', '//otro.cl', null]) assert.equal(e(`enlace(${JSON.stringify(malo)}, 'Ver')`), '');
  assert.match(e(`enlace('https://gam.cl/es/?a=1&b=2', 'Ver')`), /href="https:\/\/gam\.cl\/es\/\?a=1&#38;b=2"/);
  assert.equal(e(`esc('<img src=x onerror="a">')`), '&#60;img src=x onerror=&#34;a&#34;&#62;');
});

test('el formulario pide lo justo y dice qué falta', () => {
  const e = enero('12:00'), bien = `{ nombre: 'Sala Nueva', direccion: 'Agustinas 1025, Santiago', cuentan: 'Teatro, de jueves a sábado', contacto: 'sala@teatro.cl' }`;
  igual(e(`revisarPedido(${bien})`), []);
  igual(e(`revisarPedido({ ...${bien}, contacto: '+56 9 1234 5678' })`), []);
  igual(e(`revisarPedido({ nombre: '', direccion: '', cuentan: '', contacto: '1234' }).map(f => f[0])`), ['nombre', 'direccion', 'cuentan', 'contacto']);
  assert.equal(e(`yaEsta('MUSEO').id`), 'm');
  assert.equal(e(`yaEsta('Sala Nueva')`), undefined);
});

test('la solicitud lleva lo que se escribió y dónde buscarlo', () => {
  const e = enero('12:00'), carta = contacto => e(`carta({ nombre: 'Sala Nueva', direccion: 'Agustinas 1025, Santiago', cuentan: 'Teatro', contacto: '${contacto}', apodo: '' })`);
  assert.equal(carta('sala@teatro.cl').replyto, 'sala@teatro.cl');
  assert.equal(carta('22 345 6789').replyto, undefined);
  assert.equal(carta('22 345 6789').contacto, '22 345 6789');
  assert.equal(carta('22 345 6789').mapa, 'https://www.openstreetmap.org/search?query=Agustinas+1025%2C+Santiago');
});

test('si el formulario falla, el correo ya va escrito', () => {
  const e = enero('12:00'), enlace = e(`porCorreo({ nombre: 'Sala & Café', direccion: 'Agustinas 1', cuentan: 'Teatro "chico"\\ny danza', contacto: '22 345 6789' })`);
  const u = new URL(enlace);
  assert.equal(u.protocol, 'mailto:');
  assert.equal(u.searchParams.get('subject'), 'Sumar Sala & Café');
  assert.match(u.searchParams.get('body'), /Dirección: Agustinas 1\n\nTeatro "chico"\ny danza\n\nContacto: 22 345 6789$/);
});

test('las estaciones de una línea se ordenan desde la más cercana', () => {
  const e = enero('12:00');
  e(`['a', 'b', 'c'].forEach((id, i) => { estaciones[id].lat = i; })`);
  igual(e(`cercaDe(lineas.L1.estaciones, { lat: 1.8, lon: -70.6 })`), ['c', 'b', 'a']);
  igual(e(`lineas.L1.estaciones`), ['a', 'b', 'c']);
  igual(e(`[20, 420, 960, 3240].map(aCuanto)`), ['a 100 m', 'a 400 m', 'a 1 km', 'a 3,2 km']);
});
