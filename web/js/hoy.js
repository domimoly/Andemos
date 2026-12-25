const CINE = ['pelicula', 'documental'], ESCENA = ['teatro', 'danza', 'musica'];
const plan = { dia: null, linea: '', gratis: false, abiertos: new Set() };
const IRRENUNCIABLES = ['01-01', '05-01', '09-18', '09-19', '12-25'];
const vispera = f => ['12-24', '12-31'].includes(f.slice(5));
const sumar = (f, n) => new Date(Date.parse(f) + n * 864e5).toISOString().slice(0, 10);
const semana = f => new Date(f).getUTCDay() || 7;
const DIA = { timeZone: 'UTC', weekday: 'long' };

function turnosDel(l, f) {  // [] es cerrado; null, que no se sabe
  if (l.cerrado) return [];
  if (l.fechas?.[f]) return l.fechas[f];
  if (IRRENUNCIABLES.includes(f.slice(5))) return [];
  return l.abre ? l.abre[semana(f)] ?? [] : null;
}

function alcanza([desde, hasta], f, antes = 0) {  // hoy sirve lo que no ha empezado o lo que cierra en más de 45 minutos, contando el viaje
  if (f !== hoy()) return true;
  const [h, m] = ahora().split(':').map(Number), en = t => { const [a, b] = t.split(':').map(Number); return a * 60 + b - h * 60 - m; };
  return hasta ? en(hasta) >= 45 + antes : !desde || en(desde) > antes;
}

function horasDe(l, a, f, antes) {  // a qué horas se puede ir ese día: [inicio] si es una función, [abre, cierra] si es una visita
  if (l.cerrado || f < a.desde || f > a.hasta || (a.dias && !a.dias.includes(semana(f)))) return [];
  const horas = a.hora?.match(/\d\d:\d\d/g) ?? [], turnos = turnosDel(l, f), suelta = a.desde === a.hasta;
  if (!suelta && turnos && !turnos.length) return [];
  let lista = [horas];
  if (horas.length && !a.hora.includes(' a ')) lista = horas.map(h => [h]);
  else if (turnos?.length && !(CINE.includes(a.clase) || ESCENA.includes(a.clase))) lista = turnos.map(([x, y]) => [x > (horas[0] ?? '') ? x : horas[0], y < (horas[1] ?? '99') ? y : horas[1]]).filter(([x, y]) => x < y);
  else if (!horas.length && a.clase === 'exposicion') return [];
  return lista.filter(t => alcanza(t, f, antes));
}

const esGratis = (l, a) => a?.precio ? /^gratis/i.test(a.precio) : l.gratis === 1;
const GRUPOS = [
  ['recientes', 'Disfruta de estas exposiciones recientes', RELOJ],
  ['cine', '¿Ganas de ver algo?', trazo(TIPOS.cine[2])],
  ['escena', 'Teatro, danza y música en vivo', NOTA],
  ['ultimas', 'Última oportunidad', AVISO],
  ['ninos', '¿Vas con niños?', trazo(TIPOS.planetario[2])],
  ['otras', 'También puedes ir a', AGENDA],
  ['gratis', 'Abierto y gratis', ENTRADA],
];

function sugerir(f, linea, soloGratis) {
  const orden = lineas[linea]?.estaciones, grupos = Object.fromEntries(GRUPOS.map(([g]) => [g, []])), usados = new Set();
  const cerca = Object.values(lugares).map(l => [l, bajada(l, orden)]).filter(([, c]) => c), demora = c => c.viaje ? c.viaje.t + c.min : 0;
  const todas = cerca.flatMap(([l, c]) => (l.actividades ?? []).filter(a => !soloGratis || esGratis(l, a)).map(a => ({ l, c, a, horas: horasDe(l, a, f, demora(c)) }))).filter(x => x.horas.length);
  const grupoDe = ({ a }) => CINE.includes(a.clase) ? 'cine' : a.familia && a.clase !== 'exposicion' ? 'ninos' : ESCENA.includes(a.clase) ? 'escena' : a.clase !== 'exposicion' ? 'otras' : a.hasta <= sumar(f, 10) ? 'ultimas' : a.desde >= sumar(f, -60) ? 'recientes' : null;
  for (const x of todas) {
    const g = grupoDe(x);
    if (g) { grupos[g].push(x); usados.add(x.l.id); }
  }
  const abiertos = cerca.filter(([l]) => l.resumen && (!soloGratis || l.gratis === 1)).map(([l, c]) => ({ l, c, horas: (turnosDel(l, f) ?? []).filter(t => alcanza(t, f, demora(c))) })).filter(x => x.horas.length && !usados.has(x.l.id));
  for (const x of abiertos) if (x.l.familia || x.l.gratis) grupos[x.l.familia ? 'ninos' : 'gratis'].push(x);

  const inicio = x => x.horas[0][0] ?? '99';
  grupos.recientes.sort((x, y) => y.a.desde.localeCompare(x.a.desde));
  grupos.ultimas.sort((x, y) => x.a.hasta.localeCompare(y.a.hasta));
  grupos.gratis.sort((x, y) => y.horas.at(-1)[1].localeCompare(x.horas.at(-1)[1]) || x.c.min - y.c.min);
  for (const g of ['cine', 'escena', 'otras']) grupos[g].sort((x, y) => inicio(x).localeCompare(inicio(y)));
  for (const g of ['recientes', 'ultimas']) {  // un museo con siete exposiciones ocupa un solo lugar en la lista
    grupos[g] = Object.values(Object.groupBy(grupos[g], x => x.l.id)).map(([x, ...resto]) => ({ ...x, mas: resto.length }));
  }
  if (estaciones[salida]) for (const g in grupos) grupos[g].sort((x, y) => demora(x.c) - demora(y.c));
  return grupos;
}

function tarjeta({ l, c, a, horas, mas }, f) {
  const e = estaciones[c.estacion], funcion = horas[0].length === 1, [abre, cierra] = [horas[0][0], horas.at(-1)[1]];
  const abierto = f === hoy() && abre <= ahora();
  const marcas = [
    f === hoy() && cerrada(e.id) && [AVISO, 'Estación cerrada ahora', 'ojo'],
    funcion && vuelta(horas.at(-1)[0], a, c) && [RELOJ, vuelta(horas.at(-1)[0], a, c), 'ojo'],
    a?.clase === 'documental' && [trazo(TIPOS.cine[2]), 'Documental'],
    !funcion && cierra && [RELOJ, vispera(f) && !l.fechas?.[f] ? `Normalmente ${abre} a ${cierra}` : abierto ? `Cierra a las ${cierra}` : `${abre} a ${cierra}`],
    !horas[0].length && [RELOJ, a.desde === a.hasta ? 'Confirma la hora' : 'Confirma día y hora'],
    a && a.desde !== a.hasta && a.hasta === f && [AGENDA, 'Último día'],
    [ENTRADA, a?.precio ? a.precio[0].toUpperCase() + a.precio.slice(1) : { 0: 'Pagado', 1: 'Gratis', 2: a ? null : 'Gratis y pagado' }[l.gratis]],
    a && a.desde !== a.hasta && a.hasta !== f && !ESCENA.includes(a.clase) && [AGENDA, cuando(a)],
  ].filter(x => x && x[1]);
  return `<li class="lugar" data-lugar="${esc(l.id)}">
    <p class="min ${funcion ? 'a-las' : ''}">${funcion ? horas.map(h => h[0]).join('<br>') : `${c.min}<small>min</small>`}</p>
    <div><h3><button data-ver="${esc(l.id)}" data-actividad="${esc(a?.titulo)}">${esc(a?.titulo ?? l.nombre)}</button>${botonGuardar(l, a)}</h3>
      ${a?.quien ? `<p>${esc(a.quien)}</p>` : ''}
      <p class="dato">${icono(l.tipo)}<span>${esc(a ? l.nombre : l.resumen ?? TIPOS[l.tipo][1])}</span></p>
      ${c.viaje ? tramo(c.viaje) : ''}
      <button class="metro" data-ir="estacion/${e.id}" data-marca="${esc(l.id)}">${c.viaje ? '' : e.lineas.map(insignia).join('')}<span>${c.viaje?.n ? 'Bajas en ' : ''}${esc(e.nombre)}${funcion ? `, a ${c.min} min` : ''}</span></button>
      ${ponerEtiquetas(marcas.map(([d, t, clase]) => [d, esc(t).replace('Hasta el ', 'Hasta <em class="largo">el </em>'), clase]))}
      <p class="enlaces">${comoLlegar(l, e)}${a ? enlace(a.enlace, 'Ver más').replace('<a ', '<a class="largo" ') : `<button class="mas largo" data-ver="${esc(l.id)}">Ver ficha</button>`}${porWhatsapp(l, a, [enPalabras(f, { ...DIA, day: 'numeric', month: 'long' }).replace(',', ''), funcion ? `a las ${horas.map(h => h[0]).join(' y ')}` : cierra && `de ${abre} a ${cierra}`].filter(Boolean).join(', '))}${funcion ? alCalendario(l, a, f, horas[0][0]) : ''}</p>
      ${mas ? `<button class="mas" data-ver="${esc(l.id)}">Y ${plural(mas, 'exposición más', 'exposiciones más')} ahí mismo</button>` : ''}</div></li>`;
}

function verHoy() {
  if (!plan.dia || plan.dia < hoy()) plan.dia = hoy();
  const proximos = Array.from({ length: 7 }, (_, i) => sumar(hoy(), i));
  const corto = (f, i) => i < 2 ? ['Hoy', 'Mañana'][i] : new Date(f).toLocaleDateString('es-CL', { timeZone: 'UTC', weekday: 'short', day: 'numeric' }).replace('.', '').replace(',', '');
  panel.innerHTML = `
    <header class="plan"><h2>¿Qué hago hoy?</h2><button data-gratis aria-pressed="${plan.gratis}">${ENTRADA}Solo gratis</button><p id="dia-elegido"></p></header>
    <div class="filtros">
      <div class="tipos" data-flechas role="group" aria-label="Día">${proximos.map((f, i) => `<button data-dia="${f}">${corto(f, i)}</button>`).join('')}</div>
      <div class="acotar">${elegirEstacion('salida', 'Mi estación', salida)}<label><span>Cerca de</span><select id="plan-linea" aria-label="Cerca de"><option value="">Toda la red</option>${Object.values(lineas).map(l => `<option value="${l.id}" ${plan.linea === l.id ? 'selected' : ''}>${l.nombre}</option>`).join('')}</select></label></div>
    </div>
    <ul id="lista"></ul>`;
  ponerFlechas();
  $('#plan-linea').addEventListener('input', ev => { plan.linea = ev.target.value; plan.abiertos.clear(); pintarPlan(); encuadrarPlan(); });
  $('#salida').addEventListener('input', ev => { ponerMia(ev.target.value); plan.abiertos.clear(); pintarPlan(); encuadrarPlan(); });
  pintarPlan();
}

const largo = f => enPalabras(f, { ...DIA, day: 'numeric', month: 'long' });

function bloque(f, visibles) {
  const grupos = sugerir(f, plan.linea, plan.gratis), ya = [...visibles];
  const aviso = IRRENUNCIABLES.includes(f.slice(5)) ? 'Es feriado irrenunciable y casi todo cierra. Esto es lo que sí tiene función.'
    : vispera(f) ? 'Víspera de feriado: varios lugares cierran más temprano. Confirma antes de salir.' : '';
  const temas = GRUPOS.map(([g, titulo, dibujo]) => {
    const lista = grupos[g].filter(x => !ya.some(y => y.l === x.l && y.a === x.a)), ver = plan.abiertos.has(`${f}/${g}`) || lista.length <= 4 ? lista : lista.slice(0, 3);
    if (!lista.length) return '';
    visibles.push(...ver);
    return `<li class="grupo tema">${dibujo}<h3>${titulo}</h3></li>${ver.map(x => tarjeta(x, f)).join('')}
      ${ver.length < lista.length ? `<li class="resto"><button data-abrir="${f}/${g}">Ver ${lista.length - ver.length} más</button></li>` : ''}`;
  }).join('');
  return temas && (aviso ? `<li class="aviso">${aviso}</li>` : '') + temas;
}

function avisoVieja() {  // sin internet, o si la página dejó de actualizarse, la cartelera puede ser de hace días
  const leido = window.ANDEMOS?.leido;
  return leido && Date.now() / 1000 - leido > 3 * 86400 ? `<li class="aviso">Esta cartelera se leyó el ${enPalabras(diaDe(new Date(leido * 1000)))}. Puede faltar algo nuevo.</li>` : '';
}

const POCAS = 4;  // con menos ideas que estas para hoy, también se muestran las de mañana

function pintarPlan() {
  const f = plan.dia, esHoy = f === hoy(), visibles = [];
  panel.querySelectorAll('[data-dia]').forEach(b => b.setAttribute('aria-pressed', b.dataset.dia === f));
  $('[data-gratis]').setAttribute('aria-pressed', plan.gratis);
  $('#dia-elegido').textContent = `${largo(f)}${esHoy ? `, ${ahora()}` : ''}`;
  const cuerpo = bloque(f, visibles), acotado = plan.linea || plan.gratis;
  const siguiente = esHoy && visibles.length < POCAS ? bloque(sumar(f, 1), visibles) : '';
  const nada = `<li class="vacio"><b>${esHoy && ahora() > '17' ? 'Por hoy ya no queda nada' : 'No tenemos nada anotado para este día'}${acotado ? ' con esos filtros' : ''}.</b>${siguiente ? '' : acotado ? '<button data-soltar>Quitar los filtros</button>' : `<button data-dia="${sumar(f, 1)}">Ver el día siguiente</button>`}</li>`;
  const todo = avisoVieja() + (cuerpo || nada) + (siguiente && `<li class="otro-dia"><b>Mañana</b><span>${largo(sumar(f, 1))}</span></li>${siguiente}`);
  if (todo === plan.pintado && $('#lista').children.length) return;
  plan.pintado = todo;
  document.querySelectorAll('.marcado').forEach(x => x.classList.remove('marcado'));
  $('#lista').innerHTML = todo;
  delPlan = new Set([...visibles.map(x => x.c.estacion), ...estaciones[salida] ? [salida] : []]);
  ponerPines(visibles.map(x => x.l.id));
  ajustar();
}

function encuadrarPlan() {
  if (!enPines.length) return encuadrar(Object.keys(estaciones));
  const puntos = [...enPines.map(sitio), ...[...delPlan].map(id => [estaciones[id].lat, estaciones[id].lon])];
  mapa.fitBounds(L.latLngBounds(puntos), { padding: [40, 40], maxZoom: 15.5, animate: !quieto() });
}

panel.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b || vista.seccion !== 'hoy') return;
  const { dia: d, gratis, abrir: g, soltar } = b.dataset;
  if (d) { plan.dia = d; plan.abiertos.clear(); }
  if (gratis !== undefined) plan.gratis = !plan.gratis;
  if (g) plan.abiertos.add(g);
  if (soltar !== undefined) { plan.linea = $('#plan-linea').value = ''; plan.gratis = false; }
  if (d || gratis !== undefined || g || soltar !== undefined) pintarPlan();
  if (d || gratis !== undefined || soltar !== undefined) { panel.scrollTop = 0; encuadrarPlan(); }
});
