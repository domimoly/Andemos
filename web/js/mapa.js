const METROS_MIN = 80 / 1.3;
const marcas = {}, cuentas = {}, puntos = {}, trazos = {}, capas = {}, telas = {}, vias = [], pintables = [];
let mapa, radio, anillo, pines, rotulos, nombres, comunas, numeros;

function dibujar(datos, fondo) {
  mapa = L.map('mapa', { zoomControl: false, minZoom: 9, maxZoom: 17, zoomSnap: .25, wheelPxPerZoomLevel: 90 }).setView([-33.46, -70.65], 11);
  L.control.zoom({ position: 'bottomright', zoomInTitle: 'Acercar', zoomOutTitle: 'Alejar' }).addTo(mapa);
  mapa.attributionControl.setPrefix(false).addAttribution('<a href="#/acerca">Acerca</a>© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>');
  mapa.attributionControl.getContainer().addEventListener('click', ev => { if (ev.target.matches('[href^="#"]')) { ev.preventDefault(); irA('acerca'); } });
  ['parques', 'calles', 'rotulos', 'lineas', 'puntos', 'estaciones', 'cuentas'].forEach((n, i) => { mapa.createPane(n).style.zIndex = 300 + i * 40; });
  ['rotulos', 'cuentas'].forEach(n => { mapa.getPane(n).style.pointerEvents = 'none'; });
  const [rl, rp, re] = ['lineas', 'puntos', 'estaciones'].map(n => L.svg({ pane: n, padding: .5 }));
  anillo = rl;

  const suelo = L.canvas({ pane: 'parques', padding: .5 });
  telas.calles = L.canvas({ pane: 'calles', padding: .5 });
  fondo.parques.forEach(p => tela(L.polygon(abrir(p), { renderer: suelo, stroke: false, fillOpacity: 1, interactive: false }), 'parque', 'fillColor').addTo(mapa));
  capas.autopistas = tela(L.polyline(fondo.autopistas.map(p => abrir(p, 1)), { renderer: telas.calles, weight: 3.5, interactive: false }), 'autopista').addTo(mapa);
  capas.rio = tela(L.polyline(fondo.rio.map(p => abrir(p)), { renderer: telas.calles, interactive: false }), 'agua').addTo(mapa);
  capas.grandes = tela(L.polyline(fondo.grandes.map(p => abrir(p, 1)), { renderer: telas.calles, weight: 2, interactive: false }), 'calle').addTo(mapa);
  vias.push(...fondo.grandes.map(p => [p, 0]));
  comunas = datos.comunas.map(c => L.marker([c.lat, c.lon], { pane: 'rotulos', interactive: false, keyboard: false, icon: L.divIcon({ className: 'comuna', html: esc(c.nombre), iconSize: null }) }).addTo(mapa));

  const bordes = datos.lineas.map(l => L.polyline(l.trazo, { className: 'borde', weight: 9, renderer: rl, interactive: false }).addTo(mapa));
  datos.lineas.forEach((l, i) => { trazos[l.id] = [bordes[i], L.polyline(l.trazo, { color: l.color, weight: 5, renderer: rl, interactive: false }).addTo(mapa)]; });

  datos.lugares.forEach(l => {
    const p = L.circleMarker([l.lat, l.lon], { radius: 4.5, className: 'pto fuera', renderer: rp }).addTo(mapa);
    p.bindTooltip(`${esc(l.nombre)}<small>${l.cerca ? `A ${l.cerca.min} min de ${esc(estaciones[l.cerca.estacion].nombre)}` : 'A más de 15 min del Metro'}</small>`, { className: 'rotulo', direction: 'top', offset: [0, -5] });
    p.on('click', () => {
      if (vista.linea) marcar(l.id, true);
      else if (l.cerca) irA(`estacion/${l.cerca.estacion}`, l.id);
      else p.openTooltip();
    }).on('mouseover', () => vista.linea && marcar(l.id));
    p.getElement().dataset.punto = l.id;
    puntos[l.id] = p;
  });

  datos.estaciones.forEach(e => {
    const m = L.circleMarker([e.lat, e.lon], { radius: 6, className: 'est', renderer: re });
    m.on('click', () => irA(`estacion/${e.id}`)).addTo(mapa);
    marcas[e.id] = m;
    cuentas[e.id] = L.marker([e.lat, e.lon], { pane: 'cuentas', interactive: false, keyboard: false, icon: L.divIcon({ className: 'cuenta', iconSize: [0, 0], html: '<b></b>' }) }).addTo(mapa).getElement();
  });
  numeros = L.layerGroup(datos.lineas.flatMap(l => [[0, 1], [-1, -2]].map(([punta, otra]) => {
    const [a, b] = [punta, otra].map(i => estaciones[l.estaciones.at(i)]);
    const m = L.marker([a.lat, a.lon], { pane: 'rotulos', interactive: false, keyboard: false, icon: L.divIcon({ className: '', iconSize: [0, 0], html: `<span class="numero" style="${tinte(l.id)}">${l.id}</span>` }) });
    m.rumbo = Math.atan2(b.lat - a.lat, (a.lon - b.lon) * .835);
    return m;
  }))).addTo(mapa);
  mapa.on('zoomend', () => { agrupar(); ajustar(); });
}

function abrir(f, desde = 0) {
  const p = [];
  let y = 0, x = 0;
  for (let i = desde; i < f.length; i += 2) p.push([(y += f[i]) / 1e5, (x += f[i + 1]) / 1e5]);
  return p;
}

const color = n => {  // el canvas necesita el color ya resuelto, no la variable
  const m = document.body.appendChild(document.createElement('i'));
  m.style.color = `var(--${n})`;
  const c = getComputedStyle(m).color;
  m.remove();
  return c;
};
function tela(capa, n, propiedad = 'color') {
  pintables.push(() => capa.setStyle({ [propiedad]: color(n) }));
  capa.setStyle({ [propiedad]: color(n) });
  return capa;
}

function dibujarCalles(d) {
  nombres = d.nombres;
  capas.medianas = tela(L.polyline(d.medianas.map(p => abrir(p, 1)), { renderer: telas.calles, weight: 2, interactive: false }), 'calle');
  capas.chicas = tela(L.polyline(d.chicas.map(p => abrir(p, 1)), { renderer: telas.calles, weight: 1.5, interactive: false }), 'calle');
  vias.push(...d.medianas.map(p => [p, 1]), ...d.chicas.map(p => [p, 2]));
  for (const v of vias) {
    const puntos = abrir(v[0], 1);
    let largo = 0;
    for (let i = 1; i < puntos.length; i++) {
      const [a, b] = [puntos[i - 1], puntos[i]], l = Math.hypot((a[1] - b[1]) * .835, a[0] - b[0]);
      if (l > largo) { largo = l; v[2] = [a, b]; }
    }
  }
  mapa.on('moveend', rotular);
  ajustar();
  rotular();
}

function rotular() {
  rotulos?.remove();
  const z = mapa.getZoom();
  if (z < 14 || !nombres) return;
  const alrededor = mapa.getBounds().pad(-.02), puestos = [], marcadores = [];
  for (const [f, rango, tramo] of vias) {
    const nombre = nombres[f[0]];
    if (!nombre || !tramo || rango > z - 14.5) continue;
    const medio = [(tramo[0][0] + tramo[1][0]) / 2, (tramo[0][1] + tramo[1][1]) / 2];
    if (!alrededor.contains(medio)) continue;
    const a = mapa.latLngToLayerPoint(tramo[0]), b = mapa.latLngToLayerPoint(tramo[1]), c = a.add(b).divideBy(2);
    const texto = nombre.replace(/^Avenida /, 'Av. '), ancho = texto.length * 6.2 + 8;
    if (a.distanceTo(b) < ancho || puestos.some(q => q.n === nombre ? q.c.distanceTo(c) < 420 : Math.abs(q.c.x - c.x) < (q.w + ancho) / 2.6 && Math.abs(q.c.y - c.y) < 22)) continue;
    let giro = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
    if (giro > 90 || giro < -90) giro += 180;
    puestos.push({ n: nombre, c, w: ancho * Math.max(.3, Math.abs(Math.cos(giro * Math.PI / 180))) });
    marcadores.push(L.marker(medio, { pane: 'rotulos', interactive: false, keyboard: false, icon: L.divIcon({ className: '', iconSize: [0, 0], html: `<span class="via" style="rotate:${giro.toFixed(1)}deg">${esc(texto)}</span>` }) }));
    if (puestos.length > 70) break;
  }
  rotulos = L.layerGroup(marcadores).addTo(mapa);
}

function ajustar() {
  const z = mapa.getZoom(), l = lineas[vista.linea];
  $('#mapa').classList.toggle('sin-comunas', z >= 13.5 || z < 11);
  $('#mapa').classList.toggle('chicos', z < 14.5);
  const ancho = z < 13 ? 1 : z < 14.5 ? 1.6 : 2.6;
  capas.grandes.setStyle({ weight: 2 * ancho });
  capas.autopistas.setStyle({ weight: 3.2 * Math.min(ancho, 1.8) });
  capas.rio.setStyle({ weight: Math.max(4, 45 / (156543 * .835 / 2 ** z)) });  // el Mapocho mide unos 45 metros de ancho
  for (const [n, desde, base] of [['medianas', 13, 1.6], ['chicas', 14, 1.4]]) {
    if (!capas[n]) continue;
    capas[n].setStyle({ weight: base * ancho });
    if (z >= desde !== mapa.hasLayer(capas[n])) z >= desde ? capas[n].addTo(mapa).bringToBack() : capas[n].remove();
  }

  const enHoy = enPlan(), hueco = l ? separacion(l) : z < 13 || enHoy ? 0 : 26, conNumero = hueco >= 13 && !vista.estacion;
  const tamano = conNumero ? Math.min(12, Math.max(8.5, hueco / 2 + 1)) : vista.seccion === 'hoy' ? 3.5 : z < 11.5 ? 5 : 6;
  for (const [id, m] of Object.entries(marcas)) {
    m.setRadius(tamano);
    cuentas[id].hidden = !conNumero || (!!l && !l.estaciones.includes(id));
    cuentas[id].firstChild.textContent = cuantos(id);
  }
  mapa.getContainer().style.setProperty('--cuenta', `${tamano * 1.12}px`);
  acomodarComunas(nombrar(l, z, tamano));
  verPuntos();
}

function separacion(l) {
  const p = l.estaciones.map(id => mapa.latLngToLayerPoint([estaciones[id].lat, estaciones[id].lon]));
  return Math.min(...p.slice(1).map((b, i) => b.distanceTo(p[i])));
}

const cuantos = id => estaciones[id].cerca.filter(c => c[2] <= minutos && (!tipo || lugares[c[0]].tipo === tipo)).length;

const LADOS = { right: [1, 0], left: [-1, 0], top: [0, -1], bottom: [0, 1] };
const choca = (a, b) => Math.abs(a.x - b.x) < a.w + b.w && Math.abs(a.y - b.y) < a.h + b.h;

function nombrar(l, z, tamano) {
  const enHoy = enPlan(), enPantalla = id => { const { x, y } = mapa.latLngToLayerPoint(sitio(id)); return { x, y }; };
  const visibles = Object.values(estaciones).filter(e => !l || l.estaciones.includes(e.id));
  for (const [id, m] of Object.entries(marcas)) {
    if (l && !l.estaciones.includes(id)) m.unbindTooltip().puesto = null;
  }
  const punto = Object.fromEntries(visibles.map(e => [e.id, mapa.latLngToLayerPoint([e.lat, e.lon])]));
  const puesto = l ? [l.estaciones[0], l.estaciones.at(-1)] : [];
  const peso = e => (e.id === vista.estacion) * 1e4 + puesto.includes(e.id) * 1e3 + (e.lineas.length - 1) * 100 + e.cerca.length;
  const ocupado = visibles.map(e => ({ id: e.id, x: punto[e.id].x, y: punto[e.id].y, w: tamano, h: tamano }));
  if (enHoy || vista.estacion) ocupado.push(...puestos.map(id => ({ ...enPantalla(id), w: 14, h: 14 })));
  const borde = mapa.getSize(), aLaVista = c => {
    const { x, y } = mapa.layerPointToContainerPoint([c.x, c.y]);
    return x > c.w && x < borde.x - c.w && y > c.h && y < borde.y - c.h;
  };
  for (const e of visibles.sort((a, b) => peso(b) - peso(a))) {
    const elegida = e.id === vista.estacion, w = e.nombre.length * (elegida ? 5 : 3.7) * escala(), h = (elegida ? 15 : 9) * escala(), r = tamano;
    let lado = null, corre = 0;
    if (elegida && borde.x < 700) {  // en el celular el nombre ya está en el título
      marcas[e.id].unbindTooltip().puesto = null;
      continue;
    }
    if (enHoy ? delPlan.has(e.id) : l || z >= 12.75 || e.id === salida) {
      const cajas = (elegida ? [0, 24, 46] : [0]).flatMap(x => Object.entries(LADOS)
        .map(([n, [dx, dy]]) => ({ n, corre: x, id: e.id, x: punto[e.id].x + dx * (w + r + 5 + x), y: punto[e.id].y + dy * (h + r + 3 + x), w, h })));
      const tapa = caja => ocupado.filter(o => o.id !== e.id && choca(o, caja)).length, libres = cajas.filter(caja => !tapa(caja));
      const caja = libres.find(aLaVista) ?? (elegida ? cajas.filter(aLaVista).sort((a, b) => tapa(a) - tapa(b))[0] ?? cajas[0] : libres[0]);
      if (caja) ocupado.push(caja);
      lado = caja?.n ?? null;
      corre = caja?.corre ?? 0;
    }
    const m = marcas[e.id], clase = 'rotulo' + (lado ? ' fijo' : '') + (elegida ? ' grande' : '');
    const n = cuantos(e.id), puesto = [clase, lado, corre, r, n].join();
    if (m.puesto === puesto) continue;
    m.puesto = puesto;
    const [dx, dy] = LADOS[lado ?? 'right'];
    m.unbindTooltip().bindTooltip(esc(e.nombre) + (lado ? '' : `<small>${plural(n, 'lugar', 'lugares')} a ${minutos} min</small>`),
      { permanent: !!lado, className: clase, direction: lado ?? 'right', offset: [dx * (r + 4 + corre), dy * (r + 3 + corre)] });
  }
  return ocupado;
}

let recorrido;
function acomodarComunas(puestas) {
  recorrido ??= Object.values(lineas).flatMap(l => l.trazo.slice(1).flatMap((b, i) => {
    const a = l.trazo[i], partes = Math.ceil(Math.hypot(a[0] - b[0], a[1] - b[1]) / .0015);
    return Array.from({ length: partes }, (_, k) => [a[0] + (b[0] - a[0]) * k / partes, a[1] + (b[1] - a[1]) * k / partes]);
  }));
  const via = recorrido.map(p => mapa.latLngToLayerPoint(p));
  if (mapa.hasLayer(numeros)) numeros.eachLayer(m => {
    const p = mapa.latLngToLayerPoint(m.getLatLng()), nodo = m.getElement().firstChild, w = 13 * escala();
    const cajas = [0, .7, -.7, 1.3, -1.3, 2, -2].flatMap(g => [24, 32, 44].map(d => ({ x: p.x + Math.cos(m.rumbo + g) * (d + 3), y: p.y + Math.sin(m.rumbo + g) * d, w, h: 10 * escala() })));
    const caja = cajas.find(c => !via.some(v => choca(c, { x: v.x, y: v.y, w: 5, h: 5 })) && !puestas.some(q => choca(c, q))) ?? cajas.find(c => !puestas.some(q => choca(c, q))) ?? cajas[0];
    puestas.push(caja);
    nodo.style.left = `${caja.x - p.x}px`;
    nodo.style.top = `${caja.y - p.y}px`;
  });
  for (const m of comunas) {
    const p = mapa.latLngToLayerPoint(m.getLatLng()), nodo = m.getElement(), w = nodo.textContent.length * 3.5 * escala() + 3;
    const corre = [[0, 0], [0, -20], [0, 20], [-w, 0], [w, 0], [-w, -18], [w, -18], [-w, 18], [w, 18], [0, -36], [0, 36]].find(([dx, dy]) => {
      const caja = { x: p.x + dx, y: p.y + dy, w, h: 8 };
      return !via.some(v => choca(caja, { x: v.x, y: v.y, w: 8, h: 8 })) && !puestas.some(q => choca(caja, q)) && puestas.push(caja);
    });
    nodo.style.visibility = corre ? '' : 'hidden';
    if (corre) nodo.style.translate = `calc(-50% + ${corre[0]}px) calc(-50% + ${corre[1]}px)`;
  }
}

let deLaLinea = [];
function verPuntos() {
  const cerca = !vista.estacion && !enPlan() && mapa.getZoom() >= 13.5, adentro = new Set(deLaLinea);
  for (const [id, p] of Object.entries(puntos)) p.getElement()?.classList.toggle('fuera', !cerca || !!vista.linea && !adentro.has(id));
  leyenda(cerca);
}

function leyenda(conPuntos) {
  const filas = [
    Object.values(cuentas).some(c => !c.hidden) && `<li><i class="numerado">9</i>Lugares a ${minutos} min o menos</li>`,
    conPuntos && '<li><i class="punto-lugar"></i>Un lugar cultural</li>',
    red?.cerradas.length && '<li><i class="cerrada"></i>Estación cerrada</li>',
  ].filter(Boolean);
  $('#leyenda').hidden = !filas.length;
  $('#leyenda').innerHTML = `<ul>${filas.join('')}</ul>`;
}

const enPlan = () => vista.seccion === 'hoy' || vista.seccion === 'trayecto';

function verMapa() {
  const l = lineas[vista.linea], pasa = vista.seccion === 'trayecto' && camino?.camino;
  for (const [id, capas] of Object.entries(trazos)) capas.forEach(c => c.getElement().classList.toggle('lejos', !!pasa || !!l && l.id !== id));
  if (l) trazos[l.id].forEach(c => c.bringToFront());
  dibujarTrayecto();
  for (const [id, m] of Object.entries(marcas)) {
    m.getElement().classList.toggle('fuera', pasa ? !pasa.includes(id) : !!l && !l.estaciones.includes(id));
    m.getElement().classList.toggle('elegida', id === vista.estacion);
  }
  if (!vista.estacion) radio?.remove();
  if (!vista.estacion && !enPlan()) ponerPines([]);
  vista.linea || vista.estacion || pasa ? numeros.remove() : numeros.addTo(mapa);
  mapa.invalidateSize({ pan: false });
  ajustar();
  if (vista.estacion) encuadrarEstacion();
  else if (vista.seccion === 'hoy') encuadrarPlan();
  else encuadrar(pasa || (l ? l.estaciones : Object.keys(estaciones)));
}

function encuadrar(ids) {
  const ancho = mapa.getSize().x, lado = vista.linea ? ancho * .06 : 24, abajo = ancho < 800 && panel.hidden ? 176 : 34;
  mapa.fitBounds(L.latLngBounds(ids.map(id => [estaciones[id].lat, estaciones[id].lon])), { paddingTopLeft: [lado, 28], paddingBottomRight: [vista.linea ? ancho * .13 : lado, abajo], animate: !quieto() });
}

function encuadrarEstacion() {
  const e = estaciones[vista.estacion];
  mapa.fitBounds(L.latLng(e.lat, e.lon).toBounds(minutos * METROS_MIN * 2.05), { padding: [10, 10], maxZoom: 16, animate: !quieto() });
}

function ponerRadio(e) {
  radio?.remove();
  radio = L.circle([e.lat, e.lon], { radius: minutos * METROS_MIN, className: 'radio', renderer: anillo, interactive: false }).addTo(mapa);
}

const sitio = id => L.latLng(lugares[id].lat, lugares[id].lon);
let enPines = [], puestos = [], delPlan = new Set();
function ponerPines(ids) {
  enPines = [...new Set(ids)];
  agrupar();
}

function encuadrarPines(ids) {
  mapa.fitBounds(L.latLngBounds(ids.map(sitio)), { padding: [36, 36], maxZoom: 17, animate: !quieto() });
}

function agrupar() {  // los pines que quedarían encima se juntan en uno solo, con cuántos son
  pines?.remove();
  const ultimo = mapa.getZoom() >= mapa.getMaxZoom(), minimo = ultimo ? 20 : 34, grupos = [];
  for (const id of enPines) {
    const p = mapa.latLngToLayerPoint(sitio(id)), g = grupos.find(x => x.p.distanceTo(p) < minimo);
    g ? g.ids.push(id) : grupos.push({ p, ids: [id] });
  }
  puestos = grupos.map(g => g.ids[0]);
  pines = L.layerGroup(grupos.map(({ ids }) => {
    let turno = 0;
    const [id] = ids, solo = ids.length === 1, nombre = solo ? lugares[id].nombre : `${ids.length} lugares`;
    return L.marker(sitio(id), { title: nombre, alt: nombre, riseOnHover: true, icon: L.divIcon({ className: '', html: `<div class="pin${solo ? '' : ' varios'}" data-punto="${esc(ids.join(' '))}">${solo ? icono(lugares[id].tipo) : ids.length}</div>`, iconSize: [30, 30] }) })
      .on('click', () => solo || ultimo ? marcar(ids[turno++ % ids.length], true) : encuadrarPines(ids)).on('mouseover', () => solo && marcar(id));
  })).addTo(mapa);
}

const distancia = (a, b) => mapa.distance([a.lat, a.lon], [b.lat, b.lon]);
const laMasCercana = (a, sirve) => Object.values(estaciones).filter(sirve).sort((x, y) => distancia(a, x) - distancia(a, y))[0];

const repintar = () => pintables.forEach(f => f());
