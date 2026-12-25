let trayecto = recordar('andemos-trayecto') ?? {}, camino = null, soloConFecha = false;
const abiertas = new Set();

const DOBLE = trazo('<path d="M8 4.5v14.5M4.5 15.5 8 19l3.5-3.5M16 19.5V5M12.5 8.5 16 5l3.5 3.5"/>');

function verTrayecto(desde, hasta) {
  if ([desde, hasta].every(id => Object.hasOwn(estaciones, id))) trayecto = { desde, hasta };
  trayecto.desde ??= salida ?? undefined;
  panel.innerHTML = `
    <header class="plan"><h2>Mi trayecto</h2><p class="largo">Lo que tienes en las estaciones por las que ya pasas.</p></header>
    <div class="filtros">
      <div class="acotar sentido">${elegirEstacion('t-desde', 'Desde', trayecto.desde)}<button data-invertir aria-label="Cambiar el sentido" title="Cambiar el sentido">${DOBLE}</button>${elegirEstacion('t-hasta', 'Hasta', trayecto.hasta)}</div>
      ${aPie()}
      <div class="tipos" data-flechas role="group" aria-label="Qué mostrar"><button data-con-fecha="" aria-pressed="false">Todo</button><button data-con-fecha="1" aria-pressed="false">${AGENDA}Con algo estos 7 días</button></div>
    </div>
    <ul id="lista"></ul>`;
  ponerFlechas();
  for (const cual of ['desde', 'hasta']) $(`#t-${cual}`).addEventListener('input', ev => cambiarTrayecto({ ...trayecto, [cual]: ev.target.value || undefined }));
  pintarTrayecto();
}

function cambiarTrayecto(nuevo) {
  trayecto = nuevo;
  if (!salida && trayecto.desde) ponerMia(trayecto.desde);
  anotar('andemos-trayecto', trayecto);
  $('#t-desde').value = trayecto.desde ?? '';
  $('#t-hasta').value = trayecto.hasta ?? '';
  abiertas.clear();
  pintada = trayecto.desde && trayecto.hasta ? `/trayecto/${trayecto.desde}/${trayecto.hasta}` : '/trayecto';
  history.replaceState(null, '', `#${pintada}`);
  pintarTrayecto();
  verMapa();
}

const deEstosDias = l => (l.actividades ?? []).filter(a => a.hasta >= hoy() && a.desde <= sumar(hoy(), 6));

function pintarTrayecto() {
  const { desde, hasta } = trayecto;
  camino = estaciones[desde] && estaciones[hasta] && desde !== hasta ? viajes(desde)[hasta] : null;
  document.querySelectorAll('[data-min]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.min === minutos));
  document.querySelectorAll('[data-con-fecha]').forEach(b => b.setAttribute('aria-pressed', !!b.dataset.conFecha === soloConFecha));
  if (!camino) {
    delPlan = new Set();
    ponerPines([]);
    $('#lista').innerHTML = `<li class="vacio"><b>${desde && desde === hasta ? 'Elige dos estaciones distintas.' : 'Elige de dónde a dónde viajas.'}</b>Queda guardado en este navegador, así la próxima vez lo ves de inmediato.</li>`;
    return;
  }
  const pasa = camino.camino.filter(id => !cerrada(id)), enRuta = Object.groupBy(
    Object.values(lugares).filter(l => sabemos(l) && !l.cerrado && (!soloConFecha || deEstosDias(l).length))
      .map(l => masCercana(l.id, pasa)).filter(c => c && c.min <= minutos), c => c.estacion);
  const total = Object.values(enRuta).flat().length, visibles = [];
  const cuerpo = pasa.filter(id => enRuta[id]).map(id => {
    const lista = enRuta[id].sort((a, b) => !!deEstosDias(lugares[b.lugar]).length - !!deEstosDias(lugares[a.lugar]).length || a.min - b.min);
    const ver = abiertas.has(id) || lista.length <= 4 ? lista : lista.slice(0, 3);
    visibles.push(...ver.map(c => c.lugar));
    return `<li class="grupo"><button data-ir="estacion/${id}">${esc(estaciones[id].nombre)}</button>${estaciones[id].lineas.map(insignia).join('')}<span>${lista.length}</span></li>
      ${ver.map(c => fila(c, deEstosDias(lugares[c.lugar]).slice(0, 1).map(a => actividadDe(lugares[c.lugar], a)).join(''))).join('')}
      ${ver.length < lista.length ? `<li class="resto"><button data-abrir="${id}">Ver ${lista.length - ver.length} más en ${esc(estaciones[id].nombre)}</button></li>` : ''}`;
  }).join('');
  $('#lista').innerHTML = `<li class="recorrido">${tramo(camino)}<b>${plural(total, 'lugar', 'lugares')} en el camino</b></li>${cuerpo || `<li class="vacio"><b>Nada con esos filtros.</b><button data-min="15">Ver hasta 15 minutos</button></li>`}`;
  delPlan = new Set([desde, hasta, ...camino.cambios]);
  ponerPines(visibles);
  ajustar();
}

let resaltado;
function dibujarTrayecto() {  // el recorrido completo encima de la red atenuada
  resaltado?.remove();
  if (vista.seccion !== 'trayecto' || !camino) return;
  const paradas = [trayecto.desde, ...camino.cambios, trayecto.hasta], renderer = anillo;
  resaltado = L.layerGroup(camino.lineas.flatMap((id, i) => {
    const { trazo: puntos, color: tono } = lineas[id];
    const [a, b] = [paradas[i], paradas[i + 1]].map(e => puntos.reduce((mejor, p, k) => {
      const d = Math.hypot(p[0] - estaciones[e].lat, (p[1] - estaciones[e].lon) * .835);
      return d < mejor[0] ? [d, k] : mejor;
    }, [9, 0])[1]).sort((x, y) => x - y);
    const tramoDeLinea = puntos.slice(a, b + 1);
    return [L.polyline(tramoDeLinea, { className: 'borde', weight: 11, renderer, interactive: false }), L.polyline(tramoDeLinea, { color: tono, weight: 7, renderer, interactive: false })];
  })).addTo(mapa);
}

panel.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b || vista.seccion !== 'trayecto') return;
  const { invertir, conFecha, abrir: id } = b.dataset;
  if (invertir !== undefined) return cambiarTrayecto({ desde: trayecto.hasta, hasta: trayecto.desde });
  if (conFecha !== undefined) soloConFecha = !!conFecha;
  if (id) abiertas.add(id);
  if (conFecha !== undefined || id) pintarTrayecto();
});
