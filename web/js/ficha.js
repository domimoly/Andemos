const ficha = $('#ficha');
let deFicha = null, mes = null, desdeAqui = false, buscada = null;

const MES = { timeZone: 'UTC', month: 'long' };
const dias = f => Date.parse(f) / 864e5;
const enPalabras = (f, opciones = { ...MES, day: 'numeric' }) => new Date(f).toLocaleDateString('es-CL', opciones);

function meses() {
  const [a, m] = hoy().split('-').map(Number);
  return [0, 1, 2, 3].map(i => new Date(Date.UTC(a, m - 1 + i, 1)).toISOString().slice(0, 7));
}

const delMes = (l, ym) => (l.actividades ?? []).filter(a => a.desde <= `${ym}-31` && a.hasta >= `${ym}-01` && a.hasta >= hoy())
  .map(a => [(a.desde < hoy() ? a.hasta : a.desde) + (a.hora ?? ''), a]).sort(([a], [b]) => a.localeCompare(b)).map(([, a]) => a);
const distintas = lista => new Set(lista.map(a => a.titulo)).size;

const calzan = (l, q) => (l.actividades ?? []).filter((a, i, todas) => a.hasta >= hoy() && plano(`${a.titulo} ${a.quien ?? ''}`).includes(q) && todas.findIndex(x => x.titulo === a.titulo && x.hasta >= hoy()) === i);

const NOMBRES = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
function enDias(d) {  // de '23456' a 'martes a sábado'
  const n = [...d].map(Number), seguidos = n.length > 2 && n.at(-1) - n[0] === n.length - 1;
  return seguidos ? `${NOMBRES[n[0] - 1]} a ${NOMBRES[n.at(-1) - 1]}` : n.map(x => NOMBRES[x - 1]).join(' y ');
}

function cuando(a) {
  if (a.hasta === hoy()) return a.desde === a.hasta ? 'Hoy' : 'Termina hoy';
  if (a.desde <= hoy()) return dias(a.hasta) - dias(hoy()) > 100 ? `Hasta ${enPalabras(a.hasta, { ...MES, year: 'numeric' })}` : `Hasta el ${enPalabras(a.hasta)}`;
  if (a.desde === a.hasta) return enPalabras(a.desde, { ...MES, weekday: 'long', day: 'numeric' }).replace(',', '');
  return a.desde.slice(0, 7) === a.hasta.slice(0, 7) ? `${+a.desde.slice(8)} ${dias(a.hasta) - dias(a.desde) === 1 ? 'y' : 'al'} ${enPalabras(a.hasta)}` : `${enPalabras(a.desde)} al ${enPalabras(a.hasta)}`;
}

function etiquetas(l) {
  const n = distintas(delMes(l, meses()[0]));
  const lista = [
    l.cerrado && [AVISO, 'Cerrado por ahora', 'ojo'],
    [ENTRADA, { 0: 'Pagado', 1: 'Gratis', 2: 'Gratis y pagado' }[l.gratis]],
    n && [AGENDA, `${plural(n, 'actividad', 'actividades')}<em class="largo"> este mes</em>`],
    [RUEDAS, { 0: 'Sin acceso', 1: 'Accesible', 2: 'Acceso parcial' }[l.accesible]],
    [HUELLA, { 0: 'Sin mascotas', 1: 'Con mascotas', 2: 'Mascotas afuera' }[l.mascotas]],
  ].filter(x => x && x[1]);
  return ponerEtiquetas(lista);
}

const verMas = n => n > 0 ? `<button class="corto" data-otras aria-label="Ver ${n} más">+${n}</button>` : '';  // en el celular se ven dos y el resto se abre
const ponerEtiquetas = lista => lista.length ? `<p class="etiquetas">${lista.map(([dibujo, texto, clase = '']) => `<span class="${clase}">${dibujo}${texto}</span>`).join('')}${verMas(lista.length - 2)}</p>` : '';

const dato = (dibujo, titulo, valor, extra) => valor ? `<div>${dibujo}<dt>${titulo}</dt><dd>${esc(valor)}${extra ? `<small>${esc(extra)}</small>` : ''}</dd></div>` : '';

const enumerar = lista => lista.length > 1 ? `${lista.slice(0, -1).join(', ')} y ${lista.at(-1)}` : lista[0];
function loQueFalta(l) {
  const faltan = [l.gratis === undefined && 'la entrada', !l.horario && !l.actividades && 'el horario', l.accesible === undefined && 'el acceso en silla de ruedas', l.mascotas === undefined && 'si aceptan mascotas'].filter(Boolean);
  if (!faltan.length) return '';
  const donde = l.web ? enlace(l.web, 'Revisa su sitio web') : enlace(`https://www.google.com/search?q=${encodeURIComponent(`${l.nombre} ${l.comuna ?? ''} Santiago`)}`, 'Búscalo en Google');
  return `<p class="falta">${faltan.length === 4 ? `Todavía no tenemos información de este lugar, solo dónde está. ${donde}` : `Falta confirmar ${enumerar(faltan)}.`}</p>`;
}

const sugerirDato = l => enlace(`https://github.com/domimoly/Andemos/issues/new?${new URLSearchParams({ template: 'dato.yml', title: `Dato de ${l.nombre}`, lugar: l.nombre })}`, 'Sugerir un dato');

function proxima(l, a) {  // la próxima función con hora, para llevarla al calendario
  for (let f = a.desde > hoy() ? a.desde : hoy(), i = 0; f <= a.hasta && i < 60; f = sumar(f, 1), i++) {
    const [primera] = horasDe(l, a, f);
    if (primera) return primera.length === 1 ? { f, h: primera[0] } : null;
  }
  return null;
}

function alCalendario(l, a, f, h, texto) {
  const inicio = Date.parse(`${f}T${h}:00Z`), momento = n => new Date(n).toISOString().replace(/[-:]|\.000Z/g, ''), c = l.cerca, e = c && estaciones[c.estacion];
  const detalle = [e && `A ${c.min} min caminando de la estación ${e.nombre} (${e.lineas.join(' y ')})`, a.precio, !a.dura && 'La hora de término es aproximada', a.enlace].filter(Boolean).join('\n');
  const url = `https://calendar.google.com/calendar/render?${new URLSearchParams({ action: 'TEMPLATE', text: a.titulo, dates: `${momento(inicio)}/${momento(inicio + (a.dura ?? 120) * 6e4)}`, ctz: 'America/Santiago', location: [l.nombre, l.direccion, 'Santiago'].filter(Boolean).join(', '), details: detalle })}`;
  return `<a class="${texto ? '' : 'solo'}" href="${esc(url)}" target="_blank" rel="noopener" ${texto ? '' : `aria-label="Agregar ${esc(a.titulo)} a Google Calendar" title="Agregar a Google Calendar"`}>${AGENDAR}${texto ?? ''}</a>`;
}

const actividadDe = (l, a) => `<div class="halla"><button data-ver="${esc(l.id)}" data-actividad="${esc(a.titulo)}">${AGENDA}<span>${esc(a.titulo)}<small>${a.hasta < hoy() ? 'Ya terminó' : cuando(a)}</small></span></button>${botonGuardar(l, a)}</div>`;

function abrirFicha(id) {
  deFicha = lugares[id];
  mes = meses().find(m => delMes(deFicha, m).some(a => !buscada || a.titulo === buscada)) ?? meses()[0];
  const l = deFicha, c = bajada(l), e = c && estaciones[c.estacion], conAgenda = meses().filter(m => delMes(l, m).length);
  ficha.innerHTML = `
    <header>
      <p class="dato">${icono(l.tipo)}<span>${TIPOS[l.tipo][1]}</span></p>
      <button class="cerrar" data-cerrar aria-label="Cerrar">${trazo('<path d="M6 6l12 12M18 6 6 18"/>')}</button>
      <h2>${esc(l.nombre)}</h2>
      <p class="resumen" id="resumen">${esc(l.resumen ?? '')}</p>
    </header>
    ${l.cerrado ? `<p class="ojo-ficha">${AVISO}Su sitio web avisa que está cerrado temporalmente.</p>` : ''}
    ${e ? `<button class="metro" data-ir="estacion/${e.id}" data-marca="${esc(id)}">${e.lineas.map(insignia).join('')}<span>A ${c.min} min de ${esc(e.nombre)}</span></button>${c.viaje ? `<div class="desde">Desde ${esc(estaciones[salida].nombre)}${tramo(c.viaje)}</div>` : ''}` : '<p class="metro">A más de 15 min del Metro</p>'}
    <dl>
      ${dato(ENTRADA, 'Entrada', { 0: 'Pagada', 1: 'Gratis', 2: 'Según la actividad' }[l.gratis], l.precio)}
      ${dato(HUELLA, 'Mascotas', { 0: 'No se permiten', 1: 'Se permiten', 2: 'Solo afuera' }[l.mascotas], l.nota)}
      ${dato(RUEDAS, 'Silla de ruedas', { 0: 'Sin acceso', 1: 'Accesible', 2: 'Acceso parcial' }[l.accesible])}
      ${dato(RELOJ, 'Horario', l.horario)}
      ${dato(PIN, 'Dirección', [l.direccion, l.comuna].filter(Boolean).join(', '))}
    </dl>
    ${loQueFalta(l)}
    <p class="enlaces">${comoLlegar(l, e)}${botonGuardar(l, null, true)}${porWhatsapp(l, null, l.horario, 'Compartir')}${enlace(l.web, 'Sitio web')}${enlace(l.wiki, 'Wikipedia')}</p>
    ${l.redes ? `<p class="redes" aria-label="Redes sociales">${Object.entries(REDES).filter(([r]) => esWeb(l.redes[r])).map(([r, nombre]) => `<a href="${esc(l.redes[r])}" target="_blank" rel="noopener"><i class="de-${r}"></i>${nombre}</a>`).join('')}</p>` : ''}
    ${conAgenda.length ? `<section class="agenda">
      <h3>Actividades</h3>
      <div class="meses" role="group" aria-label="Mes">${conAgenda.map(m => `<button data-mes="${m}">${enPalabras(m, { ...MES, month: 'short' }).replace('.', '')} <small>(${delMes(l, m).length})</small></button>`).join('')}</div>
      <ul id="del-mes"></ul>
    </section>` : ''}
    <p class="fuente">${l.revisado ? `Revisado el ${enPalabras(l.revisado)}. ${l.fuente ? enlace(l.fuente, 'Ver la fuente') : ''}<br>` : ''}¿Falta algo o cambió? ${sugerirDato(l)}</p>`;
  pintarMes();
  if (!ficha.open) ficha.showModal();
  ficha.scrollTop = 0;
  ficha.querySelector('.buscada')?.scrollIntoView({ block: 'center' });
  if (!l.resumen && l.wiki && !red?.fijo) resumirDeWikipedia(l);
}

function pintarMes() {
  if (!$('#del-mes')) return;
  ficha.querySelectorAll('[data-mes]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mes === mes));
  $('#del-mes').innerHTML = delMes(deFicha, mes).map(a => `<li class="${a.titulo === buscada ? 'buscada' : ''}">
      <b>${esc(a.titulo)}</b>${a.quien ? `<span>${esc(a.quien)}</span>` : ''}
      <span>${[cuando(a), a.dias && enDias(a.dias), a.hora, a.precio].filter(Boolean).map(esc).join(', ')}</span>
      <p>${enlace(a.enlace, 'Más información')}${proxima(deFicha, a) ? alCalendario(deFicha, a, proxima(deFicha, a).f, proxima(deFicha, a).h, 'Al calendario') : ''}</p></li>`).join('');
}

async function resumirDeWikipedia(l) {
  try {
    const { pathname, origin } = new URL(l.wiki);
    const { extract } = await (await fetch(`${origin}/api/rest_v1/page/summary/${pathname.split('/').pop()}`)).json();
    const corto = extract?.match(/^.{40,260}?[.](?=\s|$)/s)?.[0];
    if (corto && deFicha === l) $('#resumen').innerHTML = `${esc(corto)} <small>De Wikipedia, CC BY-SA</small>`;
  } catch { /* sin internet la ficha se ve igual, solo que sin resumen */ }
}

ficha.addEventListener('close', () => {  // la ficha es una parada más del historial: cerrarla es volver atrás
  if (!location.hash.includes('~')) return;
  if (!desdeAqui) return history.replaceState(null, '', location.hash.split('~')[0]);
  desdeAqui = false;
  history.back();
});

ficha.addEventListener('click', ev => {
  if (ev.target === ficha || ev.target.closest('[data-cerrar]')) ficha.close();
  const m = ev.target.closest('[data-mes]');
  if (m) { mes = m.dataset.mes; pintarMes(); }
});
