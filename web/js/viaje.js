const POR_ESTACION = 2, POR_TRANSBORDO = 5;  // minutos aproximados, para comparar viajes entre sí
let salida = recordar('andemos-salida'), calculados = {};

function viajes(origen) {  // el mejor camino a cada estación; no se puede cambiar de línea donde está cerrado
  const clave = origen + JSON.stringify(red?.cerradas ?? []);
  if (calculados.clave === clave) return calculados.llega;
  const cola = estaciones[origen].lineas.map(l => ({ id: origen, l, t: 0, n: 0, camino: [origen], cambios: [], lineas: [l] })), visto = new Set(), llega = {};
  while (cola.length) {
    cola.sort((a, b) => a.t - b.t);
    const p = cola.shift(), donde = `${p.id}/${p.l}`;
    if (visto.has(donde)) continue;
    visto.add(donde);
    llega[p.id] ??= p;
    const orden = lineas[p.l].estaciones, i = orden.indexOf(p.id);
    for (const id of [orden[i - 1], orden[i + 1]]) if (id) cola.push({ ...p, id, t: p.t + POR_ESTACION, n: p.n + 1, camino: [...p.camino, id] });
    if (cierre(p.id)) continue;
    for (const l of estaciones[p.id].lineas) if (l !== p.l) cola.push({ ...p, l, t: p.t + POR_TRANSBORDO, cambios: [...p.cambios, p.id], lineas: [...p.lineas, l] });
  }
  calculados = { clave, llega };
  return llega;
}

function bajada(l, ids) {  // sin salida, la estación más cercana; con salida, donde el viaje completo es más corto
  if (!estaciones[salida]) return masCercana(l.id, ids);
  const llega = viajes(salida), total = c => c.viaje.t + c.min + (cerrada(c.estacion) ? 100 : 0);
  return paradas(l, ids).map(c => ({ ...c, viaje: llega[c.estacion] })).sort((a, b) => total(a) - total(b))[0] ?? null;
}

let yo = null, porCercania = true;  // la ubicación no se guarda: se pierde al cerrar la página
const miPunto = () => yo ?? estaciones[salida];
const ubicarme = () => new Promise((listo, falla) => navigator.geolocation.getCurrentPosition(p => listo(yo = { lat: p.coords.latitude, lon: p.coords.longitude }), falla, { timeout: 10000 }));
const cercaDe = (ids, punto) => [...ids].sort((a, b) => distancia(punto, estaciones[a]) - distancia(punto, estaciones[b]));
const aCuanto = metros => metros < 950 ? `a ${Math.max(1, Math.round(metros / 100))}00 m` : `a ${(metros / 1000).toLocaleString('es-CL', { maximumFractionDigits: 1 })} km`;

function tramo({ n, cambios, lineas: usadas }) {
  if (!n) return '<p class="viaje"><span>Es tu estación</span></p>';
  const donde = cambios.length ? `, cambias en ${cambios.map(id => esc(estaciones[id].nombre)).join(' y ')}` : ', sin transbordo';
  return `<p class="viaje">${usadas.map(insignia).join('<b>›</b>')}<span>${plural(n, 'estación', 'estaciones')}${donde}</span></p>`;
}

function elegirEstacion(id, titulo, valor) {
  const todas = Object.values(estaciones).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'));
  return `<label><span>${titulo}</span><select id="${id}" aria-label="${titulo}"><option value="">${titulo === 'Mi estación' ? 'Elige tu estación' : `${titulo}…`}</option>${todas
    .map(e => `<option value="${e.id}" ${valor === e.id ? 'selected' : ''}>${esc(e.nombre)} (${e.lineas.join(', ')})</option>`).join('')}</select></label>`;
}

function ponerMia(id) {
  if (salida && marcas[salida]) marcas[salida].puesto = null;
  salida = id || null;
  anotar('andemos-salida', salida);
  for (const [e, m] of Object.entries(marcas)) m.getElement().classList.toggle('mia', e === salida);
  document.querySelectorAll('[data-mia]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mia === salida));
}

function pintarMia() {
  const e = estaciones[salida];
  $('#mia').innerHTML = e
    ? `<p>${CASA}Tu estación</p><button data-ir="estacion/${e.id}"><b>${esc(e.nombre)}</b><span>${plural(e.cerca.length, 'lugar', 'lugares')} cerca</span></button>`
    : `<p><b>¿Qué hay cerca de tu estación?</b> Museos, teatros y cines a 15 minutos caminando.</p>${elegirEstacion('mi-estacion', 'Mi estación')}`;
  $('#mi-estacion')?.addEventListener('input', ev => { ponerMia(ev.target.value); if (salida) irA(`estacion/${salida}`); });
}

function vuelta(h, a, c) {  // una función que termina cerca del cierre del Metro se avisa antes de ir
  if (!a.dura) return enMinutos(h) >= 21 * 60 && 'Termina tarde: el Metro cierra a las 23:00';
  const fin = enMinutos(h) + a.dura, enAnden = fin + c.min;
  return enAnden > CIERRA ? `Termina a las ${comoHora(fin)}, ya sin Metro` : enAnden > CIERRA - 30 && `Termina a las ${comoHora(fin)}, justo para volver en Metro`;
}
